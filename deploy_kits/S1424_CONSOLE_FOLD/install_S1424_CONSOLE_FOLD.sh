#!/bin/bash
# install_S1424_CONSOLE_FOLD.sh -- S1424 (the parent, S727, 16-Dec-2026; clean-up step 6): the Command console's file, every section written once.
#   /root/finance/owner_console.py alone. No page, no table, no crontab line changes. clinic-finance restarted.
#   [1/5] kit sums  [2/5] the ground  [3/5] walk 19/19 (old = new, and the whole reading from the live database's copy)
#   [4/5] backup, place, read back, compile, one reading made in place  [5/5] restart, health, log, this step done on the plan card.
#   DRY=1: [1]-[3].
#   --undo: bash /root/deploy/repo/deploy_kits/S1424_CONSOLE_FOLD/install_S1424_CONSOLE_FOLD.sh --undo
set -u
KIT="S1424_CONSOLE_FOLD"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"
SPY="${SPY:-$ROOT/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
FPORT="${FPORT:-8106}"; FSVC="${FSVC:-clinic-finance}"
F="$FD/owner_console.py"; P=61ba8445; B="$F.bak_S1424_$P"; TMPF="$FD/.owner_console.py.s1424"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1424_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
NEW="$(awk '$2=="owner_console.py"{print $1}' "$KDIR/TO_PINS.md5")"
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
swap_in() { \cp "$1" "$TMPF" && chmod --reference="$2" "$TMPF" && chown --reference="$2" "$TMPF" && mv -f "$TMPF" "$F"; }
put_back() { [ "$(m8 "$F")" = "$P" ] && { CHANGED=0; return 0; }
  if [ "$(m8 "$B")" = "$P" ] && swap_in "$B" "$B" && [ "$(m8 "$F")" = "$P" ]; then say "   owner_console.py back: $P"; CHANGED=0; return 0; fi
  say "   !! owner_console.py NOT back: $(m8 "$F")"; return 1; }
restarts() { "$SYSTEMCTL" restart "$FSVC" || true; }
healths() { echo "finance $(wait200 "$FPORT" /finance/healthz)"; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restarts; say "   restarted: $(healths). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restarts; fi
  release; rm -rf "${SCR:?}"; rm -f "$TMPF"
  find "$KDIR" -maxdepth 1 -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-600}" "$SPY" -W ignore -B "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  h="$(m5 "$F")"; [ "${h:0:8}" = "$P" ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  [ "$h" = "$NEW" ] || stop "!! --undo: owner_console.py is ${h:0:8}, neither S1424's nor the one before it - not undoing. Tell Claude."
  take_lock "--undo:" undo; CHANGED=1; put_back || { restarts; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  restarts; H="$(healths)"; FINISHED=1; release
  echo "$H" | grep -qE "finance [^2]" && { say "!! --undo: the file back but $H - tell Claude"; exit 1; }
  say "$KIT: UNDONE (the file back; $H)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing installed"
[ "$(m5 "$KDIR/owner_console.py")" = "$NEW" ] || stop "!! [1/5] owner_console.py is not as pinned - nothing installed"
say "   [1/5] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/5] $SPY is not there - STOP. Tell Claude."
[ "$(m5 "$F")" = "$NEW" ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
[ "$(m8 "$F")" = "$P" ] || stop "!! [2/5] owner_console.py is $(m8 "$F"), not $P - it changed after this kit was built. Nothing changed. Tell Claude."
[ -f "$FD/finance.db" ] || stop "!! [2/5] no finance.db - STOP. Tell Claude."
say "   [2/5] the ground: the file at its pin"
\cp -p "$F" "$SCR/old.py"
say "   [3/5] comparing old and new, up to two minutes ..."
W="$(py "$KDIR/walk_s1424.py" "$SCR/old.py" "$KDIR/owner_console.py" "$FD" "$FD/finance.db")"
R="$(echo "$W" | grep -E '^RESULT ' | tail -1)"
[ "$R" = "RESULT S1424 19/19" ] || { echo "$W" | grep -E "^FAIL|Error" | head -5 | cut -c1-200; stop "!! [3/5] the walk: ${R:-no result} - nothing installed. Send a photo of this screen to Claude."; }
say "   [3/5] walk 19/19 . the whole reading made by both files is the same"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/5]" install
\cp -p "$F" "$B" && chmod 600 "$B" && [ "$(m8 "$B")" = "$P" ] || stop "!! [4/5] the backup did not read back - nothing placed"
CHANGED=1
swap_in "$KDIR/owner_console.py" "$SCR/old.py" && [ "$(m5 "$F")" = "$NEW" ] || restore "[4/5] owner_console.py did not read back"
py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$F" "$SCR/c.pyc" >/dev/null || restore "[4/5] it does not compile in place"
Y="$(py "$F" --build --db "$FD/finance.db" --out "$SCR/reading.dat" | tail -1)"; [ -s "$SCR/reading.dat" ] && echo "$Y" | grep -q "^console reading written" || restore "[4/5] a reading could not be made: $(echo "$Y" | cut -c1-120)"
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/5] forced red (rehearsal)"
say "   [4/5] placed and read back: $(m8 "$F") (backup .bak_S1424_$P) . one reading made in place, $(echo "$Y" | grep -oE 'sections not read: .*' | cut -c1-80)"
T0="$(date +%s)"; restarts; H="$(healths)"
echo "$H" | grep -qE "finance [^2]" && restore "[5/5] after the restart: $H"
sleep "${NAP:-3}"; bad=$(slog | grep -iE "owner_console|NOT mounted|console_build" | grep -iE "Traceback|Error|NOT mounted|NOT loaded" | head -3)
[ -z "$bad" ] || restore "[5/5] the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
X="$(PLAN_FINANCE_DB="$FD/finance.db" py "$FD/cleanup_plan.py" --done p6 --kit S1424 | tail -1 | cut -c1-80)"
say "   [5/5] restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): $H . the log clean . the plan: $X"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
