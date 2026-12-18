#!/bin/bash
# install_S1476_DARPAN_HOME.sh -- S1476 (the parent, S736, 18-Dec-2026; the owner's 'ok' 18:57 on mock-up v4, board DarpanMorning).
#   NEW /root/finance/darpan_home.py . /root/portal/home_frame.py (whole file: Darpan's row and his three bars). No cron, no table, no setting.
#   clinic-portal, staff-register and clinic-finance restarted.
#   [1/5] kit sums  [2/5] the ground  [3/5] walk 14/14: everybody else's answers equal; his home, his bars, his switch; the page read from a COPY of the database
#   [4/5] backup, place, read back, compile  [5/5] restart, health, log.
#   DRY=1: [1]-[3].   His home alone off / on, at once:  touch /root/finance/_off/S1476   .   rm -f /root/finance/_off/S1476
#   --undo: bash /root/deploy/repo/deploy_kits/S1476_DARPAN_HOME/install_S1476_DARPAN_HOME.sh --undo
set -u
KIT="S1476_DARPAN_HOME"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; PD="${PD:-$ROOT/portal}"
SPY="${SPY:-$ROOT/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
FPORT="${FPORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; RPORT="${RPORT:-8099}"; RSVC="${RSVC:-clinic-portal}"; GPORT="${GPORT:-8044}"; GSVC="${GSVC:-staff-register}";
FILES="$FD/darpan_home.py:ABSENT $PD/home_frame.py:4d9b713d"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1476_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
pin() { awk -v f="$(basename "$1")" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$RSVC" -u "$GSVC" -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
tmpn() { echo "$(dirname "$1")/.$(basename "$1").s1476"; }
swap_in() { local t q="$3"; [ -e "$q" ] || q="$FD/staff_home.py"; t="$(tmpn "$1")"; \cp "$2" "$t" && chmod --reference="$q" "$t" && chown --reference="$q" "$t" && mv -f "$t" "$1"; }
put_back() { local r=0 e f p b
  for e in $FILES; do f="${e%:*}"; p="${e##*:}"; b="$f.bak_S1476_$p"; [ "$(m8 "$f")" = "$p" ] && continue
    if [ "$p" = ABSENT ]; then rm -f "${f:?}"; [ -e "$f" ] && { say "   !! $(basename "$f") still there"; r=1; } || say "   $(basename "$f") taken away again"; continue; fi
    if [ "$(m8 "$b")" = "$p" ] && swap_in "$f" "$b" "$b" && [ "$(m8 "$f")" = "$p" ]; then say "   $(basename "$f") back: $p"; else say "   !! $(basename "$f") NOT back: $(m8 "$f")"; r=1; fi; done
  [ $r = 0 ] && CHANGED=0; return $r; }
restarts() { local x; for x in "$RSVC" "$GSVC" "$FSVC"; do "$SYSTEMCTL" restart "$x" || true; done; }
healths() { echo "portal $(wait200 "$RPORT" /portal/health) . register $(wait200 "$GPORT" /register/login) . finance $(wait200 "$FPORT" /finance/healthz)"; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restarts; say "   restarted: $(healths). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restarts; fi
  release; rm -rf "${SCR:?}"; for e in $FILES; do rm -f "$(tmpn "${e%:*}")"; done
  find "$KDIR" -maxdepth 1 -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-600}" "$SPY" -W ignore -B "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  same=1; for e in $FILES; do f="${e%:*}"; p="${e##*:}"; h="$(m5 "$f")"; [ "${h:0:8}" = "$p" ] || same=0
    [ "${h:0:8}" = "$p" ] || [ "$h" = "$(pin "$f")" ] || stop "!! --undo: $(basename "$f") is ${h:0:8}, neither S1476's nor the one before it - not undoing. Tell Claude."; done
  [ $same = 1 ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  take_lock "--undo:" undo; CHANGED=1; put_back || { restarts; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  restarts; H="$(healths)"; FINISHED=1; release
  echo "$H" | grep -qE "(portal|register|finance) [^2]" && { say "!! --undo: files back but $H - tell Claude"; exit 1; }
  say "$KIT: UNDONE (home_frame.py back, darpan_home.py gone; $H)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing installed"
for e in $FILES; do [ "$(m5 "$KDIR/$(basename "${e%:*}")")" = "$(pin "${e%:*}")" ] || stop "!! [1/5] $(basename "${e%:*}") is not as pinned - nothing installed"; done
say "   [1/5] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/5] $SPY is not there - STOP. Tell Claude."
all=1; for e in $FILES; do [ "$(m5 "${e%:*}")" = "$(pin "${e%:*}")" ] || all=0; done
[ $all = 1 ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
for e in $FILES; do f="${e%:*}"; [ "$(m8 "$f")" = "${e##*:}" ] || stop "!! [2/5] $(basename "$f") is $(m8 "$f"), not ${e##*:} - it changed after this kit was built. Nothing changed. Tell Claude."; done
for n in staff_home.py shavez_home.py home_foot.py; do grep -q S1401_HOME_FRAME "$FD/$n" || stop "!! [2/5] $n is not on the frame (S1401) - nothing changed. Tell Claude."; done
say "   [2/5] the ground: home_frame.py at its pin, darpan_home.py not there yet"
mkdir -p "$SCR/new" "$SCR/old"
\cp -p "$PD/home_frame.py" "$SCR/old/"; \cp "$KDIR/darpan_home.py" "$KDIR/home_frame.py" "$SCR/new/"
DB="${FINDB:-$FD/finance.db}"; py -c 'import sqlite3,sys; a=sqlite3.connect("file:%s?mode=ro"%sys.argv[1],uri=True); b=sqlite3.connect(sys.argv[2]); a.backup(b); b.close()' "$DB" "$SCR/copy.db" >/dev/null && [ -s "$SCR/copy.db" ] || stop "!! [3/5] the database could not be copied for the walk - nothing installed"
W="$(py "$KDIR/walk_s1476.py" "$SCR/old/home_frame.py" "$SCR/new" "$FD" "$PD" "$ROOT/staff_register" "$SCR/copy.db")"; rm -f "$SCR/copy.db"
r() { echo "$1" | grep -E '^RESULT ' | tail -1; }
[ "$(r "$W")" = "RESULT S1476 14/14" ] || { echo "$W" | grep -E "^FAIL|Error" | head -5 | cut -c1-200; stop "!! [3/5] the walk: $(r "$W") - nothing installed. Send a photo of this screen to Claude."; }
say "   [3/5] walk 14/14 . $(echo "$W" | grep -oE '[0-9]+ answers equal' | tr '\n' ' '): everybody else as before"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/5]" install
for e in $FILES; do f="${e%:*}"; p="${e##*:}"; b="$f.bak_S1476_$p"; [ "$p" = ABSENT ] && continue; \cp -p "$f" "$b" && chmod 600 "$b" && [ "$(m8 "$b")" = "$p" ] || stop "!! [4/5] the $(basename "$f") backup did not read back - nothing placed"; done
CHANGED=1
for e in $FILES; do f="${e%:*}"; n="$(basename "$f")"; swap_in "$f" "$SCR/new/$n" "$f" && [ "$(m5 "$f")" = "$(pin "$n")" ] || restore "[4/5] $n did not read back"
  case "$n" in *.py) :;; *) continue;; esac
  py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$f" "$SCR/c.pyc" >/dev/null || restore "[4/5] $n does not compile in place"; done
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/5] forced red (rehearsal)"
say "   [4/5] placed and read back: $(for e in $FILES; do printf '%s %s . ' "$(basename "${e%:*}")" "$(m8 "${e%:*}")"; done)(backups .bak_S1476_*)"
T0="$(date +%s)"; restarts; H="$(healths)"
echo "$H" | grep -qE "(portal|register|finance) [^2]" && restore "[5/5] after the restart: $H"
sleep "${NAP:-3}"; bad=$(slog | grep -iE "Traceback|NOT mounted|NOT loaded" | head -3)
[ -z "$bad" ] || restore "[5/5] the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [5/5] restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): $H . the log clean"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
