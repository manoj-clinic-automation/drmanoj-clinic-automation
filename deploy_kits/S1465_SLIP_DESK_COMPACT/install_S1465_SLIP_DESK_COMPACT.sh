#!/bin/bash
# install_S1465_SLIP_DESK_COMPACT.sh -- S1465 (the parent, S735, 18-Dec-2026; his FINAL 13:56). The slip desk on one compact PC screen, the next new clinic ID, his charge list from the desk
#   Phone or PC, in Termius:  publish S1465
#   After a double-click of PUBLISH_ALL.bat:  cd /root/deploy/repo && git pull --ff-only && bash deploy_kits/S1465_SLIP_DESK_COMPACT/install_S1465_SLIP_DESK_COMPACT.sh
#   [1/5] kit sums  [2/5] the ground  [3/5] the walk on a copy  [4/5] backup, place, read back, compile  [5/5] finance restarted, health, log.
#   DRY=1: [1]-[3].   --undo at the end of the line: the files back.
set -u
KIT="S1465_SLIP_DESK_COMPACT"; KDIR="$(cd "$(dirname "$0")" && pwd)"; N="S1465"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; DB="${DB:-$FD/finance.db}"
SPY="${SPY:-$ROOT/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
FPORT="${FPORT:-8106}"; FSVC="${FSVC:-clinic-finance}"
FILES="$FD/parchi_desk.py:e6a3c51c $FD/desk_charges.py:ABSENT"
REF="${FILES%%:*}"; SCR="$(mktemp -d "${TMPROOT:-/tmp}/$N.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
pin() { awk -v f="$(basename "$1")" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$FPORT/finance/healthz"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz); [ "$h" = 200 ] && break; done; echo "$h"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
tmpn() { echo "$(dirname "$1")/.$(basename "$1").$N"; }
swap_in() { local t; t="$(tmpn "$1")"; \cp "$2" "$t" && chmod --reference="$3" "$t" && chown --reference="$3" "$t" && mv -f "$t" "$1"; }
put_back() { local r=0 e f p b
  for e in $FILES; do f="${e%:*}"; p="${e##*:}"; b="$f.bak_${N}_$p"; [ "$(m8 "$f")" = "$p" ] && continue
    [ "$p" = ABSENT ] && { rm -f "$f"; [ -e "$f" ] && r=1 || say "   $(basename "$f") taken away again (new in this kit)"; continue; }
    if [ "$(m8 "$b")" = "$p" ] && swap_in "$f" "$b" "$b" && [ "$(m8 "$f")" = "$p" ]; then say "   $(basename "$f") back: $p"; else say "   !! $(basename "$f") NOT back: $(m8 "$f")"; r=1; fi; done
  [ $r = 0 ] && CHANGED=0; return $r; }
restart() { "$SYSTEMCTL" restart "$FSVC" || true; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restart; say "   restarted: finance $(wait200). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restart; fi
  release; rm -rf "${SCR:?}"; for e in $FILES; do rm -f "$(tmpn "${e%:*}")"; done
  find "$KDIR" -maxdepth 1 -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-600}" "$SPY" -W ignore -B "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  same=1; for e in $FILES; do f="${e%:*}"; p="${e##*:}"; h="$(m5 "$f")"; [ "${h:0:8}" = "$p" ] || same=0
    [ "${h:0:8}" = "$p" ] || [ "$h" = "$(pin "$f")" ] || stop "!! --undo: $(basename "$f") is ${h:0:8}, neither $N's nor the one before it (a later kit is on top) - not undoing. Tell Claude."; done
  [ $same = 1 ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  take_lock "--undo:" undo; CHANGED=1; put_back || { restart; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  restart; H="$(wait200)"; FINISHED=1; release
  [ "$H" = 200 ] || { say "!! --undo: files back but finance $H - tell Claude"; exit 1; }
  say "$KIT: UNDONE (the files back; finance $H)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing installed"
for e in $FILES; do [ -n "$(pin "${e%:*}")" ] || stop "!! [1/5] no pin for ${e%:*} - nothing installed"; done
say "   [1/5] kit sums ok"
"$SPY" -c 'import flask' >/dev/null 2>&1 || stop "!! [2/5] $SPY does not answer with flask - nothing changed. Tell Claude."
all=1; for e in $FILES; do [ "$(m5 "${e%:*}")" = "$(pin "${e%:*}")" ] || all=0; done
[ $all = 1 ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
for e in $FILES; do f="${e%:*}"; h="$(m8 "$f")"; [ "$h" = "${e##*:}" ] || stop "!! [2/5] $(basename "$f") is $h, not ${e##*:} - it changed after this kit was built. Nothing changed. Tell Claude."; done
[ -f "$DB" ] || stop "!! [2/5] $DB is not there - nothing changed. Tell Claude."
for n in owner_sheets.py desk_place.py slip_log.py; do [ -f "$FD/$n" ] || stop "!! [2/5] $n is not there - nothing changed. Tell Claude."; done
say "   [2/5] the ground: $(for e in $FILES; do printf '%s ' "$(basename "${e%:*}")"; done)at their pins"
mkdir -p "$SCR/new"; \cp "$FD"/*.py "$SCR/new/" 2>/dev/null; \cp "$FD"/*.json "$SCR/new/" 2>/dev/null
for e in $FILES; do n="$(basename "${e%:*}")"; \cp "$KDIR/$n" "$SCR/new/"; [ "$(m5 "$SCR/new/$n")" = "$(pin "$n")" ] || stop "!! [3/5] $n is not as pinned - nothing installed"; done
W="$(py "$KDIR/walk_s1465.py" "$SCR/new" "$DB")"
R="$(echo "$W" | grep -E "^RESULT $N " | tail -1)"
[ "$R" = "RESULT $N 42/42" ] || { echo "$W" | grep -E "^FAIL|Error" | head -6 | cut -c1-200; stop "!! [3/5] the walk: ${R:-no result} - nothing installed. Send a photo of this screen to Claude."; }
say "   [3/5] walk 42/42 (made-up rows, on a copy)"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/5]" install
for e in $FILES; do f="${e%:*}"; p="${e##*:}"; b="$f.bak_${N}_$p"; [ "$p" = ABSENT ] && continue; \cp -p "$f" "$b" && chmod 600 "$b" && [ "$(m8 "$b")" = "$p" ] || stop "!! [4/5] the $(basename "$f") backup did not read back - nothing placed"; done
CHANGED=1
for e in $FILES; do f="${e%:*}"; n="$(basename "$f")"; swap_in "$f" "$SCR/new/$n" "$([ -e "$f" ] && echo "$f" || echo "$REF")" && [ "$(m5 "$f")" = "$(pin "$n")" ] || restore "[4/5] $n did not read back"
  py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$f" "$SCR/c.pyc" >/dev/null || restore "[4/5] $n does not compile in place"; done
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/5] forced red (rehearsal)"
say "   [4/5] placed and read back: $(for e in $FILES; do printf '%s %s . ' "$(basename "${e%:*}")" "$(m8 "${e%:*}")"; done)(backups .bak_${N}_*)"
T0="$(date +%s)"; restart; H="$(wait200)"
[ "$H" = 200 ] || restore "[5/5] after the restart: finance $H"
sleep "${NAP:-3}"; bad=$(slog | grep -iE "Traceback|NOT mounted|NOT loaded" | head -3)
[ -z "$bad" ] || restore "[5/5] the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [5/5] restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): finance $H . the log clean"
say "$KIT: INSTALLED. Undo: the same line with --undo at its end"
