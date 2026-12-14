#!/bin/bash
# install_S1337_ADVANCES_SKIP_WORDS.sh -- S1337 (the parent, S704, 14-Dec-2026; his 'do it now' 15:15): on the Advances page a month skipped in
#   the old book reads 'Skipped: April (old book)'; the free-skip count shows only for skips this ledger recorded. NEEDS S1335.
#   FILE  /root/ledger_advances.py fa74af9d (S1335's) -> TO. No data. staff-ledger restarted.
#   [1/5] kit sums  [2/5] the ground  [3/5] walk 14/14 (control on today's file 13/14)  [4/5] backup, place, read back, compile
#   [5/5] restart, the login page 200, the log clean. DRY=1: [1]-[3].
#   --undo: bash /root/deploy/repo/deploy_kits/S1337_ADVANCES_SKIP_WORDS/install_S1337_ADVANCES_SKIP_WORDS.sh --undo
set -u
KIT="S1337_ADVANCES_SKIP_WORDS"; KDIR="$(cd "$(dirname "$0")" && pwd)"; K1335="$KDIR/../S1335_ADVANCES_PAGE"
ROOT="${ROOT:-/root}"
SPY="${SPY:-/root/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
FPORT="${LPORT:-8043}"; FSVC="${LSVC:-staff-ledger}"; FROM8="fa74af9d"
LIVE="$ROOT/ledger_advances.py"; BAK="$ROOT/ledger_advances.py.bak_S1337_$FROM8"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1337_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$1")/.$(basename "$1").s1337"; \cp "$2" "$t" && chmod --reference="$1" "$t" && chown --reference="$1" "$t" && mv -f "$t" "$1"; }
put_back() { [ "$(m8 "$LIVE")" = "$FROM8" ] && { CHANGED=0; return 0; }
  if [ "$(m8 "$BAK")" = "$FROM8" ] && swap_in "$LIVE" "$BAK" && [ "$(m8 "$LIVE")" = "$FROM8" ]; then say "   ledger_advances.py back: $FROM8"; CHANGED=0; return 0; fi
  say "   !! ledger_advances.py NOT back: $(m8 "$LIVE")"; return 1; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; "$SYSTEMCTL" restart "$FSVC" || true
  say "   restarted: ledger $(wait200 "$FPORT" /ledger/login). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; "$SYSTEMCTL" restart "$FSVC" || true; fi
  release; rm -rf "${SCR:?}"; rm -f "$ROOT/.ledger_advances.py.s1337"; find "$KDIR" "$K1335" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-600}" "$SPY" -W ignore -B "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  h="$(m5 "$LIVE")"
  [ "${h:0:8}" = "$FROM8" ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  [ "$h" = "$(pin to/ledger_advances.py)" ] || stop "!! --undo: ledger_advances.py ${h:0:8} is neither S1337's nor the one before it (a later change?) - not undoing. Tell Claude."
  take_lock "--undo:" undo; CHANGED=1; put_back || { CHANGED=0; "$SYSTEMCTL" restart "$FSVC" || true; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  "$SYSTEMCTL" restart "$FSVC" || { release; say "!! --undo: the restart failed - tell Claude"; exit 1; }
  h1="$(wait200 "$FPORT" /ledger/login)"; FINISHED=1; release
  [ "$h1" = 200 ] || { say "!! --undo: ledger_advances.py is back ($FROM8) but the ledger answered $h1 - tell Claude"; exit 1; }
  say "$KIT: UNDONE (ledger_advances.py back to $FROM8; ledger $h1)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing installed"
[ -n "$(pin to/ledger_advances.py)" ] && [ "$(m5 to/ledger_advances.py)" = "$(pin to/ledger_advances.py)" ] || stop "!! [1/5] the kit's ledger_advances.py is not as built - nothing installed"
[ "$(m5 "$ROOT/staff_ledger.py")" = "$(awk '$2=="to/staff_ledger.py"{print $1}' "$K1335/TO_PINS.md5")" ] || stop "!! [1/5] staff_ledger.py is not S1335's - is S1335 installed? Nothing changed."
say "   [1/5] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/5] $SPY is not there - STOP. Tell Claude."
[ "$(m5 "$LIVE")" = "$(pin to/ledger_advances.py)" ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
[ "$(m8 "$LIVE")" = "$FROM8" ] || stop "!! [2/5] $LIVE is $(m8 "$LIVE"), not $FROM8 (S1335's) - STOP. Tell Claude."
say "   [2/5] the ground: ledger_advances.py $FROM8 (S1335's)"
mkdir -p "$SCR/new" "$SCR/old"; \cp -p "$KDIR/to/ledger_advances.py" "$SCR/new/"; \cp -p "$LIVE" "$SCR/old/"; \cp -p "$ROOT/staff_ledger.py" "$SCR/new/"; \cp -p "$ROOT/staff_ledger.py" "$SCR/old/"
W="$(py "$KDIR/walk_s1337.py" "$SCR/new")"; WC="$(py "$KDIR/walk_s1337.py" "$SCR/old")"
WL="$(echo "$W" | grep -E '^RESULT ' | tail -1)"; CL="$(echo "$WC" | grep -E '^RESULT ' | tail -1)"
[ "$WL" = "RESULT S1337 14/14" ] || { echo "$W" | grep -E "^FAIL" | head -5; stop "!! [3/5] the walk: ${WL:-no result} - nothing installed"; }
[ "$CL" = "RESULT S1337 13/14" ] || stop "!! [3/5] the walk's control on today's file: ${CL:-no result} (must be 13/14) - nothing installed"
say "   [3/5] walk 14/14 (control on today's file 13/14)"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/5]" install
\cp -p "$LIVE" "$BAK" && chmod 600 "$BAK" && [ "$(m8 "$BAK")" = "$FROM8" ] || stop "!! [4/5] the backup did not read back - nothing placed"
CHANGED=1
swap_in "$LIVE" "$SCR/new/ledger_advances.py" && [ "$(m5 "$LIVE")" = "$(pin to/ledger_advances.py)" ] || restore "[4/5] ledger_advances.py did not read back"
py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$LIVE" "$SCR/c.pyc" >/dev/null || restore "[4/5] ledger_advances.py does not compile in place"
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/5] forced red (rehearsal)"
say "   [4/5] placed and read back: ledger_advances.py $(m8 "$LIVE") (backup $(basename "$BAK"))"
T0="$(date +%s)"; "$SYSTEMCTL" restart "$FSVC" || restore "[5/5] the restart"
c1=$(wait200 "$FPORT" /ledger/login); [ "$c1" = 200 ] || restore "[5/5] the ledger login page $c1 after the restart"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback|NOT mounted" | head -3)
[ -z "$bad" ] || restore "[5/5] the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [5/5] $FSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): ledger login $c1 . the log clean"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_S1337_ADVANCES_SKIP_WORDS.sh --undo"
