#!/bin/bash
# install_S1268_NO_OLD_BACKLOG.sh -- S1268 (the parent, S688, 13-Dec-2026). His word 16:11 IST: "why keep old backlog?"
#   /root/finance/escalate.py 7b723d6f -> TO   the lines already late when Waiting on staff began are set aside ONCE as "older
#                                                backlog": off his flags and pushes, folded in one grey line, back only if they grow.
#   Data: one 'baseline' row per such line in esc_action (by 'S1268 baseline'). clinic-finance restarted.
#   [1/5] kit sums  [2/5] the ground  [3/5] walk green, control (the live file) red  [4/5] backup, place, read back, compile
#   [5/5] restart, health, the log clean, the baseline written and counted
#   --undo: bash /root/deploy/repo/deploy_kits/S1268_NO_OLD_BACKLOG/install_S1268_NO_OLD_BACKLOG.sh --undo
set -u
KIT="S1268_NO_OLD_BACKLOG"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; FDB="${FDB:-$FD/finance.db}"
VPY="${VPY:-$ROOT/wa/venv/bin/python3}"; SPY="${SPY:-/usr/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; FPORT="${FPORT:-8106}"; FSVC="${FSVC:-clinic-finance}"
FROM=7b723d6f; F="$FD/escalate.py"; BAK="$FD/escalate.py.bak_S1268_$FROM"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1268_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
TO="$(awk '$2=="to/finance/escalate.py"{print $1}' "$KDIR/TO_PINS.md5")"
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
hz() { if [ -n "${HZ_CMD:-}" ]; then $HZ_CMD "$@"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "$@"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "http://127.0.0.1:$FPORT/finance/healthz"); [ "$h" = 200 ] && break; done; echo "$h"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$FD/.escalate.py.s1268"; \cp "$2" "$t" && chmod --reference="$1" "$t" && chown --reference="$1" "$t" && mv -f "$t" "$1"; }
unbase() { "$SPY" -c "import sqlite3,sys
c = sqlite3.connect(sys.argv[1], timeout=30)
try:
    n = c.execute(\"DELETE FROM esc_action WHERE act='baseline' AND by='S1268 baseline'\").rowcount; c.commit(); print(n)
except sqlite3.OperationalError:
    print(0)
c.close()" "$FDB"; }
put_back() { local ok=0
  if [ "$(m8 "$F")" != "$FROM" ]; then
    if [ "$(m8 "$BAK")" = "$FROM" ] && swap_in "$F" "$BAK" && [ "$(m8 "$F")" = "$FROM" ]; then say "   escalate.py back: $FROM"; else say "   !! escalate.py NOT back: $(m8 "$F")"; ok=1; fi; fi
  say "   baseline rows removed: $(unbase)"
  [ "$ok" = 0 ] && CHANGED=0; return $ok; }
restart() { "$SYSTEMCTL" restart "$FSVC"; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restart || true
  say "   restarted: finance $(wait200). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restart || true; fi
  release; rm -rf "${SCR:?}"; rm -f "$FD/.escalate.py.s1268"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
py() { local p="$1"; shift; (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-300}" "$p" -W ignore -B "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  h="$(m5 "$F")"; [ "${h:0:8}" = "$FROM" ] || [ "$h" = "$TO" ] || stop "!! --undo: escalate.py ${h:0:8} is not S1268's (a later change?) - not undoing. Tell Claude."
  take_lock "--undo:" undo; CHANGED=1; put_back || { restart || true; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  T0="$(date +%s)"; restart || { release; say "!! --undo: the restart failed - tell Claude"; exit 1; }
  h=$(wait200); FINISHED=1; release; say "$KIT: UNDONE (escalate.py back to $FROM, the backlog flagged again; finance $h)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing installed"
[ -n "$TO" ] && [ "$(m5 to/finance/escalate.py)" = "$TO" ] || stop "!! [1/5] the kit's escalate.py is not as built - nothing installed"
say "   [1/5] kit sums ok"
[ -x "$VPY" ] && [ -x "$SPY" ] || stop "!! [2/5] $VPY or $SPY is not there - STOP. Tell Claude."
[ "$(m5 "$F")" = "$TO" ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
[ "$(m8 "$F")" = "$FROM" ] || stop "!! [2/5] $F is $(m8 "$F"), not $FROM (S1267) - STOP. Tell Claude."
say "   [2/5] the ground: escalate.py $FROM (S1267)"
mkdir -p "$SCR/new" "$SCR/old"
\cp -p "$FD/owner_console.py" "$FD/owner_console.html" "$SCR/new/"; \cp -p "$FD/owner_console.py" "$FD/owner_console.html" "$F" "$SCR/old/"
\cp -p "$KDIR/to/finance/escalate.py" "$SCR/new/"
W="$(py "$SPY" "$KDIR/walk_s1268.py" "$SCR/new" "$SCR/wn")"; WC="$(py "$SPY" "$KDIR/walk_s1268.py" "$SCR/old" "$SCR/wo")"
WL="$(echo "$W" | grep -E '^RESULT ' | tail -1)"; CL="$(echo "$WC" | grep -E '^RESULT ' | tail -1)"
[ "$WL" = "RESULT S1268 45/45" ] || { echo "$W" | grep -E "FAIL|Error" | head -8 | cut -c1-200; stop "!! [3/5] the walk: ${WL:-no result} - nothing installed. Send a photo to Claude."; }
[ "$CL" = "RESULT S1268 37/45" ] || { echo "$WC" | grep FAIL | head -8 | cut -c1-200; stop "!! [3/5] the control on the live file: ${CL:-no result} (must be 37/45) - nothing installed"; }
say "   [3/5] walk 45/45; control 37/45 (the eight backlog checks red on the live file, as they must)"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/5]" install
f0=$(hz "http://127.0.0.1:$FPORT/finance/healthz"); [ "$f0" = 200 ] || stop "!! [4/5] before the install finance $f0 - nothing installed"
\cp -p "$F" "$BAK" && chmod 600 "$BAK" && [ "$(m8 "$BAK")" = "$FROM" ] || stop "!! [4/5] the backup did not read back - nothing placed"
CHANGED=1
swap_in "$F" "$KDIR/to/finance/escalate.py" && [ "$(m5 "$F")" = "$TO" ] || restore "[4/5] escalate.py did not read back"
py "$SPY" -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$F" "$SCR/c.pyc" >/dev/null || restore "[4/5] escalate.py does not compile in place"
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/5] forced red (rehearsal)"
say "   [4/5] placed and read back: escalate.py $(m8 "$F") (backup .bak_S1268_$FROM)"
T0="$(date +%s)"; restart || restore "the restart"
c2=$(wait200); [ "$c2" = 200 ] || restore "finance healthz $c2 after the restart"
sleep "${NAP:-3}"; bad=$(slog | awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' | grep -E 'escalate\.py", line|S1264|Traceback' | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
BL="$(cd "$FD" && PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout 300 "$VPY" -W ignore -B escalate.py --baseline 2>&1 | tail -1)"
echo "$BL" | grep -q "^S1268 baseline: [0-9]* late line" || restore "[5/5] the baseline did not run: $(echo "$BL" | cut -c1-120)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [5/5] $FSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): finance $c2 . the log clean . $BL"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_S1268_NO_OLD_BACKLOG.sh --undo"
