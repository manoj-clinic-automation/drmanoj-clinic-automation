#!/bin/bash
# install_S1659_ONCE_COVER.sh -- S1659 (the parent, S788, 26-Dec-2026; D7B6 second wave). /root/finance/once_save.py 9a52d705 -> TO_PINS:
#   cover(pattern, marks, owner) -- another project's module in the finance app puts its own money doors under the once-only key at its
#   mount (Sanjeevni's and NK's doors; the board tells both). Nothing else changes: the parent's covered doors, the keys, the answers.
#   [1/6] kit sums  [2/6] the ground  [3/6] walk_s1659 green, the live file red; S1652's walk 34/34 on the new file
#   [4/6] backup, place, read back, compile  [5/6] clinic-finance restarted (a few seconds), health, the log says once_save mounted
#   [6/6] the doctor's run. Any red after [4/6]: put back and restart.   DRY=1: [1]-[3].
#   --undo: bash /root/deploy/repo/deploy_kits/S1659_ONCE_COVER/install_S1659_ONCE_COVER.sh --undo
set -u
KIT="S1659_ONCE_COVER"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; SPY="${SPY:-$ROOT/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; FPORT="${FPORT:-8106}"; FSVC="${FSVC:-clinic-finance}"
K52="${K52:-/root/deploy/repo/deploy_kits/S1652_ONCE_ONLY_SAVE}"
F="$FD/once_save.py"; FROM=9a52d705
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1659_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
TO="$(awk '$2=="once_save.py"{print $1}' "$KDIR/TO_PINS.md5")"
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
healths() { echo "finance $(wait200 "$FPORT" /finance/healthz)"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$3")/.$(basename "$3").s1659"; \cp "$1" "$t" && chmod --reference="$2" "$t" && chown --reference="$2" "$t" && mv -f "$t" "$3"; }
restarts() { "$SYSTEMCTL" restart "$FSVC" || true; }
put_back() { [ "$(m8 "$F")" = "$FROM" ] && { CHANGED=0; return 0; }
  if [ "$(m8 "$F.bak_S1659_$FROM")" = "$FROM" ] && swap_in "$F.bak_S1659_$FROM" "$F.bak_S1659_$FROM" "$F" && [ "$(m8 "$F")" = "$FROM" ]; then
    say "   once_save.py back: $FROM"; CHANGED=0; return 0; fi
  say "   !! once_save.py NOT back: $(m8 "$F")"; return 1; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restarts; say "   restarted: $(healths). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restarts; fi
  release; rm -rf "${SCR:?}"; rm -f "$FD/.once_save.py.s1659"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
trap 'say "!! interrupted"; exit 1' INT TERM HUP
allgreen() { local r; r="$(echo "$1" | grep -E '^RESULT ' | tail -1)"; [ -n "$r" ] || return 1      # no RESULT line is never green (F-2459)
  echo "$r" | awk '{split($3,a,"/"); exit !(a[1]==a[2] && a[2]>0)}'; }
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-600}" "$SPY" -W ignore -B "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  [ "$(m8 "$F")" = "$FROM" ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  [ "$(m8 "$F.bak_S1659_$FROM")" = "$FROM" ] || stop "!! --undo: the backup of once_save.py is not $FROM - not undoing. Tell Claude."
  take_lock "--undo:" undo; CHANGED=1
  put_back || { restarts; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  restarts; HH="$(healths)"; FINISHED=1; release; say "$KIT: UNDONE (once_save.py $FROM back; $HH)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/6] KIT_ID.txt names another kit - nothing installed"
[ -n "$TO" ] && [ "$(m5 "$KDIR/to/once_save.py")" = "$TO" ] || stop "!! [1/6] to/once_save.py is not as built - nothing installed"
say "   [1/6] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/6] $SPY is not there - STOP. Tell Claude."
[ "$(m5 "$F")" = "$TO" ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
[ "$(m8 "$F")" = "$FROM" ] || stop "!! [2/6] $F is $(m8 "$F"), not $FROM - it changed after this kit was built. Nothing changed. Tell Claude."
[ -f "$FD/doctor_core.py" ] || stop "!! [2/6] $FD/doctor_core.py is not there - STOP. Tell Claude."
say "   [2/6] the ground: once_save.py $FROM"
py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$KDIR/to/once_save.py" "$SCR/c.pyc" >/dev/null || stop "!! [3/6] to/once_save.py does not compile here - nothing installed"
mkdir -p "$SCR/new" "$SCR/old"; \cp "$KDIR/to/once_save.py" "$FD/doctor_core.py" "$SCR/new/"; \cp -p "$F" "$FD/doctor_core.py" "$SCR/old/"
W="$(py "$KDIR/walk_s1659.py" "$SCR/new")"; WC="$(py "$KDIR/walk_s1659.py" "$SCR/old")"
allgreen "$W" || { echo "$W" | grep -E "FAIL" | head -4 | cut -c1-200; stop "!! [3/6] walk_s1659 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/6] the control (walk_s1659 on the live file) did not go red - nothing installed"
R52="(S1652's walk not found)"
if [ -f "$K52/walk_s1652.py" ]; then
  W52="$(py "$K52/walk_s1652.py" "$SCR/new" "$FD")"; W52o="$(py "$K52/walk_s1652.py" "$SCR/old" "$FD")"
  allgreen "$W52" || stop "!! [3/6] S1652's walk is not green on the new file - nothing installed"
  R52="S1652 $(echo "$W52" | grep '^RESULT' | tail -1 | awk '{print $3}') (live $(echo "$W52o" | grep '^RESULT' | tail -1 | awk '{print $3}'))"; fi
say "   [3/6] $(echo "$W" | grep '^RESULT' | tail -1); control $(echo "$WC" | grep '^RESULT' | tail -1 | awk '{print $3}') (red); $R52"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/6]" install
\cp -p "$F" "$F.bak_S1659_$FROM" && chmod 600 "$F.bak_S1659_$FROM" && [ "$(m8 "$F.bak_S1659_$FROM")" = "$FROM" ] || stop "!! [4/6] the backup of once_save.py did not read back - nothing placed"
CHANGED=1
swap_in "$KDIR/to/once_save.py" "$F" "$F" && [ "$(m5 "$F")" = "$TO" ] || restore "[4/6] once_save.py did not read back"
py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$F" "$SCR/c.pyc" >/dev/null || restore "[4/6] once_save.py does not compile in place"
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
say "   [4/6] placed and read back: once_save.py $(m8 "$F") (backup .bak_S1659_$FROM)"
T0="$(date +%s)"; restarts; HH="$(healths)"
echo "$HH" | grep -qE "finance [^2]" && restore "[5/6] after the restart: $HH"
sleep "${NAP:-3}"
slog | grep -q "once_save mounted S1652" || [ -n "${LOG_CMD:-}" ] || restore "[5/6] the log does not say that once_save.py is mounted"
bad=$(slog | grep -iE "Traceback|NOT mounted|NOT loaded" | head -3)
[ -z "$bad" ] || restore "[5/6] the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
for d in /finance/petty /finance/slips/desk /finance/console/api/doctor; do
  c="$(hz "$FPORT" "$d")"; case "$c" in 404|5??|000) restore "[5/6] the door $d answers $c";; esac; done
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/6] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [5/6] restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): $HH . the log clean . the doors answer"
if [ -z "${WALK_CMD:-}" ]; then
  N1="$(cd "$FD" && TZ=Asia/Kolkata "$SPY" -B doctor_core.py --run 2>&1 | tail -1)"
  say "   [6/6] the doctor's run: ${N1:0:300}"
fi
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
