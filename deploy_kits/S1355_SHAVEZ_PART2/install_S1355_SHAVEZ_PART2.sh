#!/bin/bash
# install_S1355_SHAVEZ_PART2.sh -- S1355 (the parent, S710, 15-Dec-2026; his 'Go' 07:03; his FINAL 16:40 14-Dec, D1423): Shavez's home,
#   part 2 -- the Call Console rows (his net missed patients today as the console's own Needs-you lines: icons, times, waiting, Call
#   back), the '<- Portal' bar + 'Upar' on his register pages, and the owner's preview ?as=shavez asking every door for HIS answers.
#   NEEDS S1353 FIRST. FILES /root/finance/shavez_home.py 95ef2fb7 (S1353) -> TO . /root/portal/calls_console.py 02020b44 -> remade from
#   its LIVE bytes . /root/staff_register/staff_register.py c1dafdcf -> remade from its LIVE bytes (make_s1355.py; F-2170).
#   No data, no cron. clinic-finance, clinic-portal and staff-register restarted.
#   [1/5] kit sums  [2/5] the ground  [3/5] walk 7/7 (control 1/6) + S1353 16/16 + S1354 6/6 on the new files  [4/5] backups, place,
#   read back, compile  [5/5] restart the three, health, the log clean.
#   DRY=1: [1]-[3].  --undo: bash /root/deploy/repo/deploy_kits/S1355_SHAVEZ_PART2/install_S1355_SHAVEZ_PART2.sh --undo
set -u
KIT="S1355_SHAVEZ_PART2"; KDIR="$(cd "$(dirname "$0")" && pwd)"; K1353="$KDIR/../S1353_SHAVEZ_HOME"; K1354="$KDIR/../S1354_LAB_HOME_TAPS"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; PD="${PD:-$ROOT/portal}"; RD="${RD:-$ROOT/staff_register}"
SPY="${SPY:-/usr/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
FPORT="${FPORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; PPORT="${PPORT:-8099}"; PSVC="${PSVC:-clinic-portal}"; RPORT="${RPORT:-8044}"; RSVC="${RSVC:-staff-register}"
SV8="95ef2fb7"; CC8="02020b44"; SR8="c1dafdcf"
LSV="$FD/shavez_home.py"; LCC="$PD/calls_console.py"; LSR="$RD/staff_register.py"
BSV="$FD/shavez_home.py.bak_S1355_$SV8"; BCC="$PD/calls_console.py.bak_S1355_$CC8"; BSR="$RD/staff_register.py.bak_S1355_$SR8"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1355_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" -u "$PSVC" -u "$RSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$1")/.$(basename "$1").s1355"; \cp "$2" "$t" && chmod --reference="$3" "$t" && chown --reference="$3" "$t" && mv -f "$t" "$1"; }
pb1() { if [ "$(m8 "$1")" != "$2" ]; then if [ "$(m8 "$3")" = "$2" ] && swap_in "$1" "$3" "$3" && [ "$(m8 "$1")" = "$2" ]; then say "   $(basename "$1") back: $2"; else say "   !! $(basename "$1") NOT back: $(m8 "$1")"; return 1; fi; fi; return 0; }
put_back() { local r=0; pb1 "$LSV" "$SV8" "$BSV" || r=1; pb1 "$LCC" "$CC8" "$BCC" || r=1; pb1 "$LSR" "$SR8" "$BSR" || r=1; [ $r = 0 ] && CHANGED=0; return $r; }
restarts() { "$SYSTEMCTL" restart "$FSVC" || true; "$SYSTEMCTL" restart "$PSVC" || true; "$SYSTEMCTL" restart "$RSVC" || true; }
healths() { echo "finance $(wait200 "$FPORT" /finance/healthz) . portal $(wait200 "$PPORT" /portal/health) . register $(wait200 "$RPORT" /register/login)"; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restarts; say "   restarted: $(healths). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restarts; fi
  release; rm -rf "${SCR:?}"; rm -f "$FD/.shavez_home.py.s1355" "$PD/.calls_console.py.s1355" "$RD/.staff_register.py.s1355"
  find "$KDIR" "$K1353" "$K1354" "$FD" -maxdepth 1 -name __pycache__ -newer "$KDIR/KIT_ID.txt" -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-600}" "$SPY" -W ignore -B "$@" 2>&1); }
mine() { [ "$(m5 "$1")" = "$(pin "$2")" ] || [ "$(m8 "$1")" = "$3" ]; }

if [ "${1:-}" = "--undo" ]; then
  [ "$(m8 "$LSV")" = "$SV8" ] && [ "$(m8 "$LCC")" = "$CC8" ] && [ "$(m8 "$LSR")" = "$SR8" ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  mine "$LSV" to/finance/shavez_home.py "$SV8" && mine "$LCC" to/portal/calls_console.py "$CC8" && mine "$LSR" to/staff_register/staff_register.py "$SR8" \
    || stop "!! --undo: a file is neither S1355's nor the one before it (a later change?) - not undoing. Tell Claude."
  take_lock "--undo:" undo; CHANGED=1; put_back || { restarts; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  restarts; H="$(healths)"; FINISHED=1; release
  echo "$H" | grep -qE "(finance|portal|register) [^2]" && { say "!! --undo: files back but $H - tell Claude"; exit 1; }
  say "$KIT: UNDONE (shavez_home.py $SV8, calls_console.py $CC8, staff_register.py $SR8; $H)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing installed"
[ "$(m5 to/finance/shavez_home.py)" = "$(pin to/finance/shavez_home.py)" ] || stop "!! [1/5] the kit's shavez_home.py is not as built - nothing installed"
[ -n "$(pin to/portal/calls_console.py)" ] && [ -n "$(pin to/staff_register/staff_register.py)" ] || stop "!! [1/5] a pin is missing - nothing installed"
for k in "$K1353:walk_s1353.py" "$K1354:walk_s1354.py"; do d="${k%%:*}"; w="${k#*:}"; s="$(awk -v w="$w" '$2==w{print $1}' "$d/SUMS.md5" 2>/dev/null)"
  [ -n "$s" ] && [ "$(m5 "$d/$w")" = "$s" ] || stop "!! [1/5] $w is missing or changed - nothing installed"; done
say "   [1/5] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/5] $SPY is not there - STOP. Tell Claude."
if [ "$(m5 "$LSV")" = "$(pin to/finance/shavez_home.py)" ] && [ "$(m5 "$LCC")" = "$(pin to/portal/calls_console.py)" ] && [ "$(m5 "$LSR")" = "$(pin to/staff_register/staff_register.py)" ]; then say "$KIT: ALREADY in place - nothing to do"; exit 0; fi
[ "$(m8 "$LSV")" = "$SV8" ] || stop "!! [2/5] $LSV is $(m8 "$LSV"), not $SV8 (S1353's) - is S1353 installed? Nothing changed. Tell Claude."
[ "$(m8 "$LCC")" = "$CC8" ] || stop "!! [2/5] $LCC is $(m8 "$LCC"), not $CC8 - STOP. Nothing changed. Tell Claude."
[ "$(m8 "$LSR")" = "$SR8" ] || stop "!! [2/5] $LSR is $(m8 "$LSR"), not $SR8 - STOP. Nothing changed. Tell Claude."
say "   [2/5] the ground: shavez_home.py $SV8 . calls_console.py $CC8 . staff_register.py $SR8"
mkdir -p "$SCR/new" "$SCR/old"
py "$KDIR/make_s1355.py" "$LCC" "$LSR" "$KDIR" "$SCR/new" > "$SCR/made.txt" || stop "!! [3/5] make_s1355.py: $(tail -1 "$SCR/made.txt") - nothing installed"
[ "$(m5 "$SCR/new/calls_console.py")" = "$(pin to/portal/calls_console.py)" ] && [ "$(m5 "$SCR/new/staff_register.py")" = "$(pin to/staff_register/staff_register.py)" ] \
  || stop "!! [3/5] the files remade from the live bytes are not the pins - nothing installed"
\cp -p "$KDIR/to/finance/shavez_home.py" "$FD/bhawna_home.py" "$FD/staff_home.py" "$FD/finance_app.py" "$FD/owner_console.html" "$PD/portal.py" "$SCR/new/"
\cp -p "$LSV" "$LCC" "$LSR" "$SCR/old/"
W="$(py "$KDIR/walk_s1355.py" "$SCR/new")"; WC="$(py "$KDIR/walk_s1355.py" "$SCR/old")"; W0="$(py "$K1353/walk_s1353.py" "$SCR/new")"; W1="$(py "$K1354/walk_s1354.py" "$SCR/new")"
r() { echo "$1" | grep -E '^RESULT ' | tail -1; }
[ "$(r "$W")" = "RESULT S1355 7/7" ] || { echo "$W" | grep -E "^FAIL" | head -5; stop "!! [3/5] the walk: $(r "$W") - nothing installed"; }
[ "$(r "$WC")" = "RESULT S1355 1/6" ] || stop "!! [3/5] the walk's control on today's files: $(r "$WC") (must be 1/6) - nothing installed"
[ "$(r "$W0")" = "RESULT S1353 16/16" ] || { echo "$W0" | grep -E "^FAIL" | head -5; stop "!! [3/5] S1353's walk on the new files: $(r "$W0") - nothing installed"; }
[ "$(r "$W1")" = "RESULT S1354 6/6" ] || { echo "$W1" | grep -E "^FAIL" | head -5; stop "!! [3/5] S1354's walk on the new files: $(r "$W1") - is S1354 installed? nothing installed"; }
say "   [3/5] walk 7/7 (control 1/6); S1353 16/16, S1354 6/6 on the new files"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/5]" install
for x in "$LSV:$BSV:$SV8" "$LCC:$BCC:$CC8" "$LSR:$BSR:$SR8"; do l="${x%%:*}"; rest="${x#*:}"; b="${rest%%:*}"; e="${rest#*:}"
  \cp -p "$l" "$b" && chmod 600 "$b" && [ "$(m8 "$b")" = "$e" ] || stop "!! [4/5] the $(basename "$l") backup did not read back - nothing placed"; done
CHANGED=1
swap_in "$LSV" "$SCR/new/shavez_home.py" "$LSV" && [ "$(m5 "$LSV")" = "$(pin to/finance/shavez_home.py)" ] || restore "[4/5] shavez_home.py did not read back"
swap_in "$LCC" "$SCR/new/calls_console.py" "$LCC" && [ "$(m5 "$LCC")" = "$(pin to/portal/calls_console.py)" ] || restore "[4/5] calls_console.py did not read back"
swap_in "$LSR" "$SCR/new/staff_register.py" "$LSR" && [ "$(m5 "$LSR")" = "$(pin to/staff_register/staff_register.py)" ] || restore "[4/5] staff_register.py did not read back"
for f in "$LSV" "$LCC" "$LSR"; do py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$f" "$SCR/c.pyc" >/dev/null || restore "[4/5] $(basename "$f") does not compile in place"; done
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/5] forced red (rehearsal)"
say "   [4/5] placed and read back: shavez_home.py $(m8 "$LSV") . calls_console.py $(m8 "$LCC") . staff_register.py $(m8 "$LSR") (backups .bak_S1355_*)"
T0="$(date +%s)"; restarts; H="$(healths)"
echo "$H" | grep -qE "(finance|portal|register) [^2]" && restore "[5/5] after the restart: $H"
sleep "${NAP:-3}"; bad=$(slog | grep -iE "Traceback|NOT mounted" | head -3)
[ -z "$bad" ] || restore "[5/5] the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [5/5] restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): $H . the log clean"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_S1355_SHAVEZ_PART2.sh --undo"
