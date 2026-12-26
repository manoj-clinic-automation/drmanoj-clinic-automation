#!/bin/bash
# install_S1660_CALL_TWO_TAPS.sh -- S1660 (the parent, S788, 26-Dec-2026; his 'yes' 12:11). /root/portal/calls_console.py a6a1ce85 -> TO_PINS:
#   the Call buttons on his Call Console ask two taps ('Tap again to call', 6 s) instead of a yes/no pop-up, which his Claude-app browser
#   cannot answer (no call was placed and nothing was said). One CSS line gives the armed button the house's yellow. Nothing else changes.
#   [1/5] kit sums  [2/5] the ground  [3/5] walk_s1660 green, the live file red  [4/5] backup, place, read back, compile
#   [5/5] clinic-portal restarted (a few seconds), health, the console's door, the log.   DRY=1: [1]-[3].
#   --undo: bash /root/deploy/repo/deploy_kits/S1660_CALL_TWO_TAPS/install_S1660_CALL_TWO_TAPS.sh --undo
set -u
KIT="S1660_CALL_TWO_TAPS"; KDIR="$(cd "$(dirname "$0")" && pwd)"
PD="${PD:-/root/portal}"; SPY="${SPY:-/root/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; RPORT="${RPORT:-8099}"; RSVC="${RSVC:-clinic-portal}"
F="$PD/calls_console.py"; FROM=a6a1ce85
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1660_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
TO="$(awk '$2=="calls_console.py"{print $1}' "$KDIR/TO_PINS.md5")"
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$RSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
healths() { echo "portal $(wait200 "$RPORT" /portal/health)"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$3")/.$(basename "$3").s1660"; \cp "$1" "$t" && chmod --reference="$2" "$t" && chown --reference="$2" "$t" && mv -f "$t" "$3"; }
restarts() { "$SYSTEMCTL" restart "$RSVC" || true; }
put_back() { [ "$(m8 "$F")" = "$FROM" ] && { CHANGED=0; return 0; }
  if [ "$(m8 "$F.bak_S1660_$FROM")" = "$FROM" ] && swap_in "$F.bak_S1660_$FROM" "$F.bak_S1660_$FROM" "$F" && [ "$(m8 "$F")" = "$FROM" ]; then
    say "   calls_console.py back: $FROM"; CHANGED=0; return 0; fi
  say "   !! calls_console.py NOT back: $(m8 "$F")"; return 1; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restarts; say "   restarted: $(healths). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restarts; fi
  release; rm -rf "${SCR:?}"; rm -f "$PD/.calls_console.py.s1660"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
trap 'say "!! interrupted"; exit 1' INT TERM HUP
allgreen() { local r; r="$(echo "$1" | grep -E '^RESULT ' | tail -1)"; [ -n "$r" ] || return 1      # no RESULT line is never green (F-2459)
  echo "$r" | awk '{split($3,a,"/"); exit !(a[1]==a[2] && a[2]>0)}'; }
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-300}" "$SPY" -W ignore -B "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  [ "$(m8 "$F")" = "$FROM" ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  [ "$(m8 "$F.bak_S1660_$FROM")" = "$FROM" ] || stop "!! --undo: the backup of calls_console.py is not $FROM - not undoing. Tell Claude."
  take_lock "--undo:" undo; CHANGED=1
  put_back || { restarts; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  restarts; HH="$(healths)"; FINISHED=1; release; say "$KIT: UNDONE (calls_console.py $FROM back: the pop-up again; $HH)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing installed"
[ -n "$TO" ] && [ "$(m5 "$KDIR/to/calls_console.py")" = "$TO" ] || stop "!! [1/5] to/calls_console.py is not as built - nothing installed"
say "   [1/5] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/5] $SPY is not there - STOP. Tell Claude."
[ "$(m5 "$F")" = "$TO" ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
[ "$(m8 "$F")" = "$FROM" ] || stop "!! [2/5] $F is $(m8 "$F"), not $FROM - it changed after this kit was built. Nothing changed. Tell Claude."
say "   [2/5] the ground: calls_console.py $FROM"
py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$KDIR/to/calls_console.py" "$SCR/c.pyc" >/dev/null || stop "!! [3/5] to/calls_console.py does not compile here - nothing installed"
W="$(py "$KDIR/walk_s1660.py" "$KDIR/to/calls_console.py")"; WC="$(py "$KDIR/walk_s1660.py" "$F")"
allgreen "$W" || { echo "$W" | grep -E "FAIL" | head -4 | cut -c1-200; stop "!! [3/5] walk_s1660 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/5] the control (walk_s1660 on the live file) did not go red - nothing installed"
say "   [3/5] $(echo "$W" | grep '^RESULT' | tail -1)$(command -v node >/dev/null || echo ' (no node here: the taps were walked at the build, 12/12)'); control $(echo "$WC" | grep '^RESULT' | tail -1 | awk '{print $3}') (red)"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/5]" install
\cp -p "$F" "$F.bak_S1660_$FROM" && chmod 600 "$F.bak_S1660_$FROM" && [ "$(m8 "$F.bak_S1660_$FROM")" = "$FROM" ] || stop "!! [4/5] the backup of calls_console.py did not read back - nothing placed"
CHANGED=1
swap_in "$KDIR/to/calls_console.py" "$F" "$F" && [ "$(m5 "$F")" = "$TO" ] || restore "[4/5] calls_console.py did not read back"
py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$F" "$SCR/c.pyc" >/dev/null || restore "[4/5] calls_console.py does not compile in place"
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/5] forced red (rehearsal)"
say "   [4/5] placed and read back: calls_console.py $(m8 "$F") (backup .bak_S1660_$FROM)"
T0="$(date +%s)"; restarts; HH="$(healths)"
echo "$HH" | grep -qE "portal [^2]" && restore "[5/5] after the restart: $HH"
sleep "${NAP:-3}"
c="$(hz "$RPORT" /portal/console)"; case "$c" in 5??|000|404) restore "[5/5] the console's door answers $c";; esac
bad=$(slog | grep -iE "Traceback|calls_console.*(fail|NOT)" | head -3)
[ -z "$bad" ] || restore "[5/5] the portal's log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [5/5] restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): $HH . /portal/console answers $c (sign-in first) . the log clean"
say "   ON: https://followup.dr-manoj.in/portal/console"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
