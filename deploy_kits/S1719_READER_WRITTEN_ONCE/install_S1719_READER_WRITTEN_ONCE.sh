#!/bin/bash
# =============================================================================
#  install_S1719_READER_WRITTEN_ONCE.sh · kit S1719 (29-Dec-2026, Scan App session 806) · plan card c2e, tidy-up 5 of 8:
#   /root/assetapp/claude_reader.py 7cb4ede6 (S1439, Sanjeevni's patch) -> TO: the plain layers bound once (clean, clean_summary,
#   _post, clean_pharmacy, read_pharmacy; PROMPT, SUMMARY_PROMPT); the pharmacy prompt's guarded chain left as it is.
#   NO behaviour change; every prompt's text the same. No data step. (DRY=1: NOTHING written.)
# =============================================================================
set -u
KIT="S1719_READER_WRITTEN_ONCE"
FROM="7cb4ede62be1aa487c1ece16dca86796"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
AD="$ROOT/assetapp"; SH="$ROOT/shared"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1719_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
say() { echo "$@"; }
m5() { md5sum "$1" 2>/dev/null | cut -d' ' -f1; }
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/SUMS.md5"; }
BAK="$AD/claude_reader.py.bak_S1719_7cb4ede6"
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
alog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$ASVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$AD"/.*.py.s1719; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
apy() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 900 "$APY" -u -W ignore -B "$@" 2>&1); }
inapp() { (cd "$AD" && PYTHONPATH="$SH" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 300 "$APY" -W ignore -B "$@" 2>&1); }
fails() { awk '/^FAILS /{n=$2} END{print (n==""?"x":n)}'; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  [ -f "$BAK" ] && \cp -p "$BAK" "$AD/claude_reader.py"
  find "$AD" -maxdepth 2 -name "claude_reader*.pyc" -delete 2>/dev/null
  "$SYSTEMCTL" restart "$ASVC" || true
  say "   back: claude_reader.py $(m5 "$AD/claude_reader.py" | cut -c1-8) (expected 7cb4ede6); scan app $(wait200 "$A_PORT" /healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
place() { local src="$1" dst="$2" p="$3" ref="$4" stg; stg="$(dirname "$dst")/.$(basename "$dst").s1719"
  { cat "$src" > "$stg" && chmod --reference="$ref" "$stg" 2>/dev/null; chown --reference="$ref" "$stg" 2>/dev/null; [ "$(m5 "$stg")" = "$p" ]; } || restore "staging $(basename "$dst")"
  mv -f "$stg" "$dst" && [ "$(m5 "$dst")" = "$p" ] || restore "the read back of $(basename "$dst")"; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for f in claude_reader.py control_s1719.py walk_s1719.py walk_s1719_app.py eq_s1719.py; do [ -n "$(pin $f)" ] || { say "!! [1/6] SUMS.md5 has no pin for $f - nothing installed"; exit 1; }; done
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "$(m5 "$AD/claude_reader.py")" = "$(pin claude_reader.py)" ]; then say "$KIT: ALREADY INSTALLED (claude_reader.py $(pin claude_reader.py | cut -c1-8))"; exit 0; fi
[ "$(m5 "$AD/claude_reader.py")" = "$FROM" ] || stop "!! [1/6] claude_reader.py $(m5 "$AD/claude_reader.py" | cut -c1-8), expected 7cb4ede6 - changed since. STOP, nothing installed. Tell Claude."
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
mkdir -p "$SCR/to" "$SCR/ctl" "$SCR/old"
\cp -p "$KDIR/claude_reader.py" "$SCR/to/"; \cp -p "$KDIR/control_s1719.py" "$SCR/ctl/claude_reader.py"; \cp -p "$AD/claude_reader.py" "$SCR/old/"
for f in "$SCR/to/claude_reader.py" "$KDIR/walk_s1719.py" "$KDIR/walk_s1719_app.py" "$KDIR/eq_s1719.py"; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$f" || stop "!! [2/6] $(basename "$f") does not compile - nothing installed"; done
say "[2/6] everything compiles"
EQ=$(apy "$KDIR/eq_s1719.py" --app "$AD" --shared "$SH" --old "$SCR/old" --new "$SCR/to" --files claude_reader.py --newok _S754_SUMMARY_BEFORE); FE=$(echo "$EQ" | fails)
[ "$FE" = 0 ] || { echo "$EQ" | grep -E "^FAIL|Traceback|Error" | head -6 | cut -c1-220; stop "!! [3/6] the code proof: $FE red - nothing installed. Send a photo of this screen to Claude."; }
NF=$(echo "$EQ" | awk '/^PASS .* functions with the same code/{n+=$3} END{print n+0}')
WR=$(apy "$KDIR/walk_s1719.py" --live "$AD" --files "$SCR/to"); FR=$(echo "$WR" | fails)
[ "$FR" = 0 ] || { echo "$WR" | grep -E "^FAIL|Traceback|Error" | head -6 | cut -c1-220; stop "!! [3/6] the reader's walk: $FR red - nothing installed. Send a photo of this screen to Claude."; }
NR=$(echo "$WR" | sed -n 's/^PASS the same \([0-9]*\) probes.*/\1/p')
WA=$(apy "$KDIR/walk_s1719_app.py" --live "$AD" --shared "$SH" --files "$SCR/to"); FA=$(echo "$WA" | fails)
[ "$FA" = 0 ] || { echo "$WA" | grep -E "^FAIL|Traceback|Error" | head -6 | cut -c1-220; stop "!! [3/6] the app's walk: $FA red - nothing installed. Send a photo of this screen to Claude."; }
NA=$(echo "$WA" | sed -n 's/^PASS the same \([0-9]*\) probes.*/\1/p')
FO=$(apy "$KDIR/walk_s1719.py" --live "$AD" --files "$SCR/ctl" | fails)
[ "$FO" != x ] && [ "$FO" -ge 1 ] || stop "!! [3/6] the control (S1439's second look dropped) fails ${FO} (at least 1 expected) - nothing installed"
say "[3/6] the code proof: ${NF} functions the same, every value and every prompt's text the same; the reader's walk ${NR} answers and the app's walk ${NA} answers as before; the control ${FO} red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walk green; NOTHING written"; exit 0; fi
a0=$(hz "$A_PORT" /healthz); [ "$a0" = 200 ] || stop "!! [4/6] before the install scan app healthz $a0 - nothing installed"
{ \cp -p "$AD/claude_reader.py" "$BAK" && [ "$(m5 "$BAK")" = "$FROM" ]; } || stop "!! [4/6] could not write the backup of claude_reader.py - nothing placed"
PLACING=1
place "$KDIR/claude_reader.py" "$AD/claude_reader.py" "$(pin claude_reader.py)" "$BAK"
EN=$(inapp -c "import claude_reader as c; print('loads:', c.VERSION, c.FOLDED, c.S841_READY, c.S973_READY, c.S1017_READY)" | tail -1)
[ "$EN" = "loads: S550.3 S1719 True True True" ] || restore "the kit's file does not load: $EN"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red after placing"
say "[4/6] claude_reader.py $(pin claude_reader.py | cut -c1-8) placed (backup $(basename "$BAK")); it loads, its three prompt steps ready"
T0=$(date +%s); "$SYSTEMCTL" restart "$ASVC" || restore "the restart of $ASVC"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
o2=$(hz "$A_PORT" /desk); case "$o2" in 302|401|403) ;; *) restore "/desk answered $o2 after the restart";; esac
sleep "${NAP:-3}"; bad=$(alog | awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' | grep -iE "NOT mounted|Traceback|claude_reader|S841:|S973:|S1017:" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
PLACING=0
say "[5/6] $ASVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c2, /desk $o2, the log clean"
say "[6/6] no data step in this kit"
say "$KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash $KDIR/undo_s1719.sh"
