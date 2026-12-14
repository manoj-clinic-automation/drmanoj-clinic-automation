#!/bin/bash
# install_S1326_BHAWNA_NO_CKBAR.sh -- S1326 (the parent, S697, 14-Dec-2026; his 'yes' 10:07 IST): the red 'Check karein: N' bar
#   (reception's whole Check karein list, kit S1022) no longer shows on Dr Bhawna's pages -- its door answers 'no bar' for the login
#   bhawna, as it already does for the owner. Check karein itself and every other login unchanged.
#   FILE  /root/finance/bhawna_home.py beba7fce (S1321's) -> TO (one hook). No data, no cron. clinic-finance restarted.
#   [1/5] kit sums  [2/5] the ground  [3/5] walk 5/5 (control on today's file 4/5) + S1321's own walk 21/21 on the new module
#   [4/5] backup, place, read back, compile  [5/5] restart, health, the door behind the front gate, the log clean. DRY=1: [1]-[3].
#   --undo: bash /root/deploy/repo/deploy_kits/S1326_BHAWNA_NO_CKBAR/install_S1326_BHAWNA_NO_CKBAR.sh --undo
set -u
KIT="S1326_BHAWNA_NO_CKBAR"; KDIR="$(cd "$(dirname "$0")" && pwd)"; K1321="$KDIR/../S1321_BHAWNA_HOME"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; PD="${PD:-$ROOT/portal}"; FDB="${FDB:-$FD/finance.db}"
SPY="${SPY:-/usr/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
FPORT="${FPORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; FROM8="beba7fce"
LIVE="$FD/bhawna_home.py"; BAK="$FD/bhawna_home.py.bak_S1326_$FROM8"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1326_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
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
swap_in() { local t="$(dirname "$1")/.$(basename "$1").s1326"; \cp "$2" "$t" && chmod --reference="$1" "$t" && chown --reference="$1" "$t" && mv -f "$t" "$1"; }
put_back() { [ "$(m8 "$LIVE")" = "$FROM8" ] && { CHANGED=0; return 0; }
  if [ "$(m8 "$BAK")" = "$FROM8" ] && swap_in "$LIVE" "$BAK" && [ "$(m8 "$LIVE")" = "$FROM8" ]; then say "   bhawna_home.py back: $FROM8"; CHANGED=0; return 0; fi
  say "   !! bhawna_home.py NOT back: $(m8 "$LIVE")"; return 1; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; "$SYSTEMCTL" restart "$FSVC" || true
  say "   restarted: finance $(wait200 "$FPORT" /finance/healthz). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; "$SYSTEMCTL" restart "$FSVC" || true; fi
  release; rm -rf "${SCR:?}"; rm -f "$FD/.bhawna_home.py.s1326"; find "$KDIR" "$K1321" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-600}" "$SPY" -W ignore -B "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  h="$(m5 "$LIVE")"
  [ "${h:0:8}" = "$FROM8" ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  [ "$h" = "$(pin to/finance/bhawna_home.py)" ] || stop "!! --undo: bhawna_home.py ${h:0:8} is neither S1326's nor the one before it (a later change?) - not undoing. Tell Claude."
  take_lock "--undo:" undo; CHANGED=1; put_back || { CHANGED=0; "$SYSTEMCTL" restart "$FSVC" || true; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  "$SYSTEMCTL" restart "$FSVC" || { release; say "!! --undo: the restart failed - tell Claude"; exit 1; }
  h1="$(wait200 "$FPORT" /finance/healthz)"; FINISHED=1; release
  [ "$h1" = 200 ] || { say "!! --undo: bhawna_home.py is back ($FROM8) but finance answered $h1 - tell Claude"; exit 1; }
  say "$KIT: UNDONE (bhawna_home.py back to $FROM8; finance $h1)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing installed"
[ -n "$(pin to/finance/bhawna_home.py)" ] && [ "$(m5 to/finance/bhawna_home.py)" = "$(pin to/finance/bhawna_home.py)" ] || stop "!! [1/5] the kit's bhawna_home.py is not as built - nothing installed"
W21="$(awk '$2=="walk_s1321.py"{print $1}' "$K1321/SUMS.md5" 2>/dev/null)"
[ -n "$W21" ] && [ "$(m5 "$K1321/walk_s1321.py")" = "$W21" ] || stop "!! [1/5] S1321's walk is missing or not as S1321 shipped it - nothing installed"
say "   [1/5] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/5] $SPY is not there - STOP. Tell Claude."
[ "$(m5 "$LIVE")" = "$(pin to/finance/bhawna_home.py)" ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
[ "$(m8 "$LIVE")" = "$FROM8" ] || stop "!! [2/5] $LIVE is $(m8 "$LIVE"), not $FROM8 (S1321's) - STOP. Tell Claude."
say "   [2/5] the ground: bhawna_home.py $FROM8 (S1321's)"
mkdir -p "$SCR/new" "$SCR/old"; \cp -p "$KDIR/to/finance/bhawna_home.py" "$SCR/new/"; \cp -p "$LIVE" "$SCR/old/"; \cp -p "$FD/finance_app.py" "$PD/portal.py" "$SCR/new/"
W="$(py "$KDIR/walk_s1326.py" "$SCR/new")"; WC="$(py "$KDIR/walk_s1326.py" "$SCR/old")"; W2="$(py "$K1321/walk_s1321.py" "$SCR/new" "$FD/petty_book.py" "$FDB")"
WL="$(echo "$W" | grep -E '^RESULT ' | tail -1)"; CL="$(echo "$WC" | grep -E '^RESULT ' | tail -1)"; W2L="$(echo "$W2" | grep -E '^RESULT ' | tail -1)"
[ "$WL" = "RESULT S1326 5/5" ] || { echo "$W" | grep -E "^FAIL" | head -5; stop "!! [3/5] the walk: ${WL:-no result} - nothing installed"; }
[ "$CL" = "RESULT S1326 4/5" ] || stop "!! [3/5] the walk's control on today's file: ${CL:-no result} (must be 4/5) - nothing installed"
[ "$W2L" = "RESULT S1321 21/21" ] || { echo "$W2" | grep -E "^FAIL" | head -5; stop "!! [3/5] S1321's walk on the new module: ${W2L:-no result} - nothing installed"; }
say "   [3/5] walk 5/5 (control on today's file 4/5); S1321's walk 21/21 on the new module"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/5]" install
\cp -p "$LIVE" "$BAK" && chmod 600 "$BAK" && [ "$(m8 "$BAK")" = "$FROM8" ] || stop "!! [4/5] the backup did not read back - nothing placed"
CHANGED=1
swap_in "$LIVE" "$SCR/new/bhawna_home.py" && [ "$(m5 "$LIVE")" = "$(pin to/finance/bhawna_home.py)" ] || restore "[4/5] bhawna_home.py did not read back"
py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$LIVE" "$SCR/c.pyc" >/dev/null || restore "[4/5] bhawna_home.py does not compile in place"
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/5] forced red (rehearsal)"
say "   [4/5] placed and read back: bhawna_home.py $(m8 "$LIVE") (backup $(basename "$BAK"))"
T0="$(date +%s)"; "$SYSTEMCTL" restart "$FSVC" || restore "[5/5] the restart"
c1=$(wait200 "$FPORT" /finance/healthz); [ "$c1" = 200 ] || restore "[5/5] finance healthz $c1 after the restart"
d1=$(door "$FPORT" /finance/checks/api/bar); case "$d1" in 302|401|403) ;; *) restore "[5/5] the bar's door answered $d1 without a login (expected the front gate)";; esac
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback|bhawna_home NOT mounted" | head -3)
[ -z "$bad" ] || restore "[5/5] the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [5/5] $FSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): finance $c1 . the bar's door $d1 behind the front gate . the log clean"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_S1326_BHAWNA_NO_CKBAR.sh --undo"
