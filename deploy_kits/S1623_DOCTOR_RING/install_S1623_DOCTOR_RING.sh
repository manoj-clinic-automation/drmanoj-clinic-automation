#!/bin/bash
# install_S1623_DOCTOR_RING.sh -- S1623 (the parent, S775, 25-Dec-2026; the doctor plan's D7, the ladder's phone rung; his "Build" 19:08).
#   An open S1 on the Doctor card rings his phone ONCE (all of them in one message; never 22:00-06:30 -- it waits for 06:30; a thing that
#   comes back, or is promoted to S1, rings again); the error watch's own ping goes quiet while the doctor rings, so he hears once.
#   /root/finance/doctor_core.py 72a1d8c3 (S1622) -> the rung . /root/finance/error_watch.py fbd97bf5 (S1620) -> one guarded block. No crontab
#   line (the doctor's 15-minute run carries the rung). Off: /root/finance/_off/S1623_RING_OFF (both go back to as before).
#   [1/6] kit sums  [2/6] the ground  [3/6] walk_s1623 green on the TO (stand-in senders, never his phone), RED on the live files
#   [4/6] backup, place, read back, compile  [5/6] clinic-finance restarted, health, the log, the doors  [6/6] the doctor's first run with
#   the rung.  Any red after [4/6]: the files put back.
#   DRY=1: [1]-[3].  --undo: bash /root/deploy/repo/deploy_kits/S1623_DOCTOR_RING/install_S1623_DOCTOR_RING.sh --undo
set -u
KIT="S1623_DOCTOR_RING"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; WD="${WD:-$ROOT/wa}"
SPY="${SPY:-$ROOT/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; 
FPORT="${FPORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; DB="${DB:-$FD/finance.db}"
C="$FD/doctor_core.py"; CFROM=72a1d8c3; G="$FD/error_watch.py"; GFROM=fbd97bf5
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1623_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
CTO="$(pin doctor_core.py)"; GTO="$(pin error_watch.py)"
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$3")/.$(basename "$3").s1623"; \cp "$1" "$t" && chmod --reference="$2" "$t" && chown --reference="$2" "$t" && mv -f "$t" "$3"; }
back_one() { local f="$1" from="$2" b="$1.bak_S1623_$2"
  if [ "$(m8 "$f")" != "$from" ]; then
    if [ "$(m8 "$b")" = "$from" ] && swap_in "$b" "$b" "$f" && [ "$(m8 "$f")" = "$from" ]; then say "   $(basename "$f") back: $from"; else say "   !! $(basename "$f") NOT back: $(m8 "$f")"; return 1; fi; fi; return 0; }
put_back() { local ok=0
  back_one "$C" "$CFROM" || ok=1; back_one "$G" "$GFROM" || ok=1
  [ "$ok" = 0 ] && CHANGED=0; return $ok; }
restarts() { "$SYSTEMCTL" restart "$FSVC" || true; }
healths() { echo "finance $(wait200 "$FPORT" /finance/healthz)"; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restarts; say "   restarted: $(healths). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restarts; fi
  release; rm -rf "${SCR:?}"; rm -f "$FD/.doctor_core.py.s1623" "$FD/.error_watch.py.s1623"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-900}" "$SPY" -W ignore -B "$@" 2>&1); }
allgreen() { echo "$1" | grep -E '^RESULT ' | tail -1 | awk '{split($3,a,"/"); exit !(a[1]==a[2] && a[2]>0)}'; }
layf() { mkdir -p "$1"; \cp -p "$FD"/*.py "$1/" 2>/dev/null; \cp -p "$FD"/*.html "$1/" 2>/dev/null
  find "$1" -maxdepth 1 \( -iname '*config*' -o -iname '*secret*' -o -iname '*keys*' -o -name '*.db*' \) -type f -delete; }
is_in() { [ "$(m5 "$C")" = "$CTO" ] && [ "$(m5 "$G")" = "$GTO" ]; }

if [ "${1:-}" = "--undo" ]; then
  if [ "$(m8 "$C")" = "$CFROM" ] && [ "$(m8 "$G")" = "$GFROM" ]; then say "-- $KIT is not installed; nothing to undo"; exit 0; fi
  for p in "$C:$CTO:$CFROM" "$G:$GTO:$GFROM"; do f="${p%%:*}"; r="${p#*:}"; to="${r%%:*}"; fr="${r#*:}"; h="$(m5 "$f")"
    [ "$h" = "$to" ] || [ "${h:0:8}" = "$fr" ] || stop "!! --undo: $(basename "$f") is ${h:0:8}, neither S1623's nor the one before it - not undoing. Tell Claude."
    [ "${h:0:8}" = "$fr" ] || [ "$(m8 "$f.bak_S1623_$fr")" = "$fr" ] || stop "!! --undo: the backup of $(basename "$f") is not $fr - not undoing. Tell Claude."; done
  take_lock "--undo:" undo; CHANGED=1; T0="$(date +%s)"; put_back || { restarts; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  restarts; HH="$(healths)"; FINISHED=1; release
  echo "$HH" | grep -qE "finance [^2]" && { say "!! --undo: the files back but $HH - tell Claude"; exit 1; }
  say "$KIT: UNDONE (doctor_core.py $CFROM . error_watch.py $GFROM back; $HH). The doctor no longer rings; the error watch pings as before."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/6] KIT_ID.txt names another kit - nothing installed"
for f in doctor_core.py error_watch.py; do [ -n "$(pin $f)" ] && [ "$(m5 "$KDIR/to/$f")" = "$(pin $f)" ] || stop "!! [1/6] to/$f is not as built - nothing installed"; done
say "   [1/6] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/6] $SPY is not there - STOP. Tell Claude."
"$SPY" -c 'import flask' >/dev/null 2>&1 || stop "!! [2/6] $SPY does not answer with flask - nothing changed. Tell Claude."
is_in && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
[ "$(m8 "$C")" = "$CFROM" ] || stop "!! [2/6] $C is $(m8 "$C"), not $CFROM - it changed after this kit was built. Nothing changed. Tell Claude."
[ "$(m8 "$G")" = "$GFROM" ] || stop "!! [2/6] $G is $(m8 "$G"), not $GFROM - it changed after this kit was built. Nothing changed. Tell Claude."
say "   [2/6] the ground: doctor_core.py $CFROM . error_watch.py $GFROM"
for f in doctor_core.py error_watch.py; do py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$KDIR/to/$f" "$SCR/c.pyc" >/dev/null || stop "!! [3/6] $f does not compile here - nothing installed"; done
[ -s "$DB" ] || stop "!! [3/6] $DB is not there - STOP. Tell Claude."
layf "$SCR/fnew"; layf "$SCR/fref"; \cp "$KDIR"/to/* "$SCR/fnew/"
if [ -n "${WALK_CMD:-}" ]; then W="$($WALK_CMD f new)"; WC="$($WALK_CMD f old)"; else
  W="$(py "$KDIR/walk_s1623.py" "$SCR/fnew")"; WC="$(py "$KDIR/walk_s1623.py" "$SCR/fref")"; fi
allgreen "$W" || { echo "$W" | grep -E "FAIL" | head -6 | cut -c1-200; stop "!! [3/6] walk_s1623 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/6] the control (walk_s1623 on the live files) did not go red - nothing installed"
say "   [3/6] $(echo "$W" | grep '^RESULT' | tail -1) on the new files (stand-in senders); control red"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/6]" install
for p in "$C:$CFROM" "$G:$GFROM"; do f="${p%%:*}"; fr="${p#*:}"
  \cp -p "$f" "$f.bak_S1623_$fr" && chmod 600 "$f.bak_S1623_$fr" && [ "$(m8 "$f.bak_S1623_$fr")" = "$fr" ] || stop "!! [4/6] the backup of $(basename "$f") did not read back - nothing placed"; done
CHANGED=1
swap_in "$KDIR/to/error_watch.py" "$G" "$G" && [ "$(m5 "$G")" = "$GTO" ] || restore "[4/6] error_watch.py did not read back"
swap_in "$KDIR/to/doctor_core.py" "$C" "$C" && [ "$(m5 "$C")" = "$CTO" ] || restore "[4/6] doctor_core.py did not read back"
for f in "$C" "$G"; do py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$f" "$SCR/c.pyc" >/dev/null || restore "[4/6] $(basename "$f") does not compile in place"; done
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
say "   [4/6] placed and read back: doctor_core.py $(m8 "$C") . error_watch.py $(m8 "$G") (backups .bak_S1623_*)"
T0="$(date +%s)"; restarts; HH="$(healths)"
echo "$HH" | grep -qE "finance [^2]" && restore "[5/6] after the restart: $HH"
sleep "${NAP:-3}"
slog | grep -q "doctor_core mounted S1621" || restore "[5/6] the log does not say that doctor_core.py is mounted"
bad=$(slog | grep -iE "Traceback|NOT mounted|NOT loaded" | head -3)
[ -z "$bad" ] || restore "[5/6] the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
for d in /finance/console /finance/console/api/doctor /finance/console/doctor.js /finance/console/api/plan /finance/packs/errors; do
  c="$(hz "$FPORT" "$d")"; case "$c" in 404|5??|000) restore "[5/6] the door $d answers $c";; esac; done
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/6] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [5/6] restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): $HH . the log clean . the doors answer"
N1="$(cd "$FD" && TZ=Asia/Kolkata "$SPY" -B doctor_core.py --run 2>&1 | tail -1)"
say "   [6/6] the doctor's run with the rung: ${N1:0:400}"
say "   ON: https://followup.dr-manoj.in/finance/console#s-doctor"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
