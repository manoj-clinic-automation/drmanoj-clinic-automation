#!/bin/bash
# install_S1354_LAB_HOME_TAPS.sh -- S1354 (the parent, S710, 15-Dec-2026; his 'Go' 07:03): Dr Bhawna's lab card shows NK's Alerts
#   (S1348: red first, a row opens its page, 'Open all alerts'); Sukhveer's off-time rows open their page on tap; F-2180: the lab
#   staff's lab card says it is coming while NK's route answers (~11 s). NEEDS S1353 FIRST (staff_home.py is built on S1353's).
#   FILES /root/finance/bhawna_home.py 280ec631 (S1332) -> TO . /root/finance/staff_home.py 02842843 (S1353) -> TO. No data, no cron.
#   clinic-finance restarted.  [1/5] kit sums  [2/5] the ground  [3/5] walk 6/6 (control 3/6) + S1353 16/16 + S1332 13/14 (S6) +
#   S1321 19/21 (W4 W6b) + S1326 5/5 + S1331 8/9 (W6) on the new files  [4/5] backups, place, read back, compile  [5/5] restart, health, log.
#   DRY=1: [1]-[3].  --undo: bash /root/deploy/repo/deploy_kits/S1354_LAB_HOME_TAPS/install_S1354_LAB_HOME_TAPS.sh --undo
set -u
KIT="S1354_LAB_HOME_TAPS"; KDIR="$(cd "$(dirname "$0")" && pwd)"
K1321="$KDIR/../S1321_BHAWNA_HOME"; K1326="$KDIR/../S1326_BHAWNA_NO_CKBAR"; K1331="$KDIR/../S1331_CASH_CARD_EMBED"; K1332="$KDIR/../S1332_LAB_STAFF_HOMES"; K1353="$KDIR/../S1353_SHAVEZ_HOME"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; PD="${PD:-$ROOT/portal}"; FDB="${FDB:-$FD/finance.db}"
SPY="${SPY:-/usr/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
FPORT="${FPORT:-8106}"; FSVC="${FSVC:-clinic-finance}"
BH8="280ec631"; SH8="02842843"
LBH="$FD/bhawna_home.py"; LSH="$FD/staff_home.py"
BBH="$FD/bhawna_home.py.bak_S1354_$BH8"; BSH="$FD/staff_home.py.bak_S1354_$SH8"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1354_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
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
swap_in() { local t="$(dirname "$1")/.$(basename "$1").s1354"; \cp "$2" "$t" && chmod --reference="$3" "$t" && chown --reference="$3" "$t" && mv -f "$t" "$1"; }
put_back() { local r=0
  if [ "$(m8 "$LBH")" != "$BH8" ]; then if [ "$(m8 "$BBH")" = "$BH8" ] && swap_in "$LBH" "$BBH" "$BBH" && [ "$(m8 "$LBH")" = "$BH8" ]; then say "   bhawna_home.py back: $BH8"; else say "   !! bhawna_home.py NOT back: $(m8 "$LBH")"; r=1; fi; fi
  if [ "$(m8 "$LSH")" != "$SH8" ]; then if [ "$(m8 "$BSH")" = "$SH8" ] && swap_in "$LSH" "$BSH" "$BSH" && [ "$(m8 "$LSH")" = "$SH8" ]; then say "   staff_home.py back: $SH8"; else say "   !! staff_home.py NOT back: $(m8 "$LSH")"; r=1; fi; fi
  [ $r = 0 ] && CHANGED=0; return $r; }
restarts() { "$SYSTEMCTL" restart "$FSVC" || true; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restarts
  say "   restarted: finance $(wait200 "$FPORT" /finance/healthz). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restarts; fi
  release; rm -rf "${SCR:?}"; rm -f "$FD/.bhawna_home.py.s1354" "$FD/.staff_home.py.s1354"
  find "$KDIR" "$K1321" "$K1326" "$K1331" "$K1332" "$K1353" "$FD" -maxdepth 1 -name __pycache__ -newer "$KDIR/KIT_ID.txt" -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-600}" "$SPY" -W ignore -B "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  hb="$(m5 "$LBH")"; hs="$(m5 "$LSH")"
  [ "${hb:0:8}" = "$BH8" ] && [ "${hs:0:8}" = "$SH8" ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  { [ "$hb" = "$(pin to/finance/bhawna_home.py)" ] || [ "${hb:0:8}" = "$BH8" ]; } && { [ "$hs" = "$(pin to/finance/staff_home.py)" ] || [ "${hs:0:8}" = "$SH8" ]; } \
    || stop "!! --undo: bhawna_home.py ${hb:0:8} / staff_home.py ${hs:0:8} are neither S1354's nor the ones before it - not undoing. Tell Claude."
  take_lock "--undo:" undo; CHANGED=1; put_back || { restarts; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  restarts; h1="$(wait200 "$FPORT" /finance/healthz)"; FINISHED=1; release
  [ "$h1" = 200 ] || { say "!! --undo: files back but finance $h1 - tell Claude"; exit 1; }
  say "$KIT: UNDONE (bhawna_home.py $BH8, staff_home.py $SH8; finance $h1)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing installed"
for f in to/finance/bhawna_home.py to/finance/staff_home.py; do [ -n "$(pin $f)" ] && [ "$(m5 $f)" = "$(pin $f)" ] || stop "!! [1/5] the kit's $f is not as built - nothing installed"; done
for k in "$K1321:walk_s1321.py" "$K1326:walk_s1326.py" "$K1331:walk_s1331.py" "$K1332:walk_s1332.py" "$K1353:walk_s1353.py"; do d="${k%%:*}"; w="${k#*:}"; s="$(awk -v w="$w" '$2==w{print $1}' "$d/SUMS.md5" 2>/dev/null)"
  [ -n "$s" ] && [ "$(m5 "$d/$w")" = "$s" ] || stop "!! [1/5] $w is missing or changed - nothing installed"; done
say "   [1/5] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/5] $SPY is not there - STOP. Tell Claude."
if [ "$(m5 "$LBH")" = "$(pin to/finance/bhawna_home.py)" ] && [ "$(m5 "$LSH")" = "$(pin to/finance/staff_home.py)" ]; then say "$KIT: ALREADY in place - nothing to do"; exit 0; fi
[ "$(m8 "$LBH")" = "$BH8" ] || stop "!! [2/5] $LBH is $(m8 "$LBH"), not $BH8 - STOP. Nothing changed. Tell Claude."
[ "$(m8 "$LSH")" = "$SH8" ] || stop "!! [2/5] $LSH is $(m8 "$LSH"), not $SH8 (S1353's) - is S1353 installed? Nothing changed. Tell Claude."
say "   [2/5] the ground: bhawna_home.py $BH8 . staff_home.py $SH8 (S1353)"
mkdir -p "$SCR/new" "$SCR/old"
\cp -p "$KDIR/to/finance/bhawna_home.py" "$KDIR/to/finance/staff_home.py" "$FD/shavez_home.py" "$FD/finance_app.py" "$FD/owner_console.html" "$PD/portal.py" "$SCR/new/"
\cp -p "$LBH" "$LSH" "$FD/shavez_home.py" "$FD/finance_app.py" "$FD/owner_console.html" "$PD/portal.py" "$SCR/old/"
W="$(py "$KDIR/walk_s1354.py" "$SCR/new")"; WC="$(py "$KDIR/walk_s1354.py" "$SCR/old")"; W0="$(py "$K1353/walk_s1353.py" "$SCR/new")"
W1="$(py "$K1332/walk_s1332.py" "$SCR/new")"; W2="$(py "$K1321/walk_s1321.py" "$SCR/new" "$FD/petty_book.py" "$FDB")"
W3="$(py "$K1326/walk_s1326.py" "$SCR/new")"; W4="$(py "$K1331/walk_s1331.py" "$SCR/new")"
r() { echo "$1" | grep -E '^RESULT ' | tail -1; }
fl() { echo "$1" | grep -E '^FAIL ' | awk '{print $2}' | tr '\n' ' ' | sed 's/ $//'; }
[ "$(r "$W")" = "RESULT S1354 6/6" ] || { echo "$W" | grep -E "^FAIL" | head -5; stop "!! [3/5] the walk: $(r "$W") - nothing installed"; }
[ "$(r "$WC")" = "RESULT S1354 3/6" ] || stop "!! [3/5] the walk's control on today's files: $(r "$WC") (must be 3/6) - nothing installed"
[ "$(r "$W0")" = "RESULT S1353 16/16" ] || { echo "$W0" | grep -E "^FAIL" | head -5; stop "!! [3/5] S1353's walk on the new files: $(r "$W0") - nothing installed"; }
[ "$(r "$W1")" = "RESULT S1332 13/14" ] && [ "$(fl "$W1")" = "S6" ] || { echo "$W1" | grep -E "^FAIL" | head -5; stop "!! [3/5] S1332's walk: $(r "$W1") (must be 13/14, S6 only) - nothing installed"; }
[ "$(r "$W2")" = "RESULT S1321 19/21" ] && [ "$(fl "$W2")" = "W4 W6b" ] || { echo "$W2" | grep -E "^FAIL" | head -5; stop "!! [3/5] S1321's walk: $(r "$W2") (must be 19/21, W4 W6b only) - nothing installed"; }
[ "$(r "$W3")" = "RESULT S1326 5/5" ] || { echo "$W3" | grep -E "^FAIL" | head -5; stop "!! [3/5] S1326's walk: $(r "$W3") - nothing installed"; }
[ "$(r "$W4")" = "RESULT S1331 8/9" ] && [ "$(fl "$W4")" = "W6" ] || { echo "$W4" | grep -E "^FAIL" | head -5; stop "!! [3/5] S1331's walk: $(r "$W4") (must be 8/9, W6 only) - nothing installed"; }
say "   [3/5] walk 6/6 (control 3/6); S1353 16/16, S1332 13/14 (S6), S1321 19/21 (W4 W6b), S1326 5/5, S1331 8/9 (W6) on the new files"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/5]" install
\cp -p "$LBH" "$BBH" && chmod 600 "$BBH" && [ "$(m8 "$BBH")" = "$BH8" ] || stop "!! [4/5] the bhawna_home.py backup did not read back - nothing placed"
\cp -p "$LSH" "$BSH" && chmod 600 "$BSH" && [ "$(m8 "$BSH")" = "$SH8" ] || stop "!! [4/5] the staff_home.py backup did not read back - nothing placed"
CHANGED=1
swap_in "$LBH" "$SCR/new/bhawna_home.py" "$LBH" && [ "$(m5 "$LBH")" = "$(pin to/finance/bhawna_home.py)" ] || restore "[4/5] bhawna_home.py did not read back"
swap_in "$LSH" "$SCR/new/staff_home.py" "$LSH" && [ "$(m5 "$LSH")" = "$(pin to/finance/staff_home.py)" ] || restore "[4/5] staff_home.py did not read back"
for f in "$LBH" "$LSH"; do py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$f" "$SCR/c.pyc" >/dev/null || restore "[4/5] $(basename "$f") does not compile in place"; done
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/5] forced red (rehearsal)"
say "   [4/5] placed and read back: bhawna_home.py $(m8 "$LBH") . staff_home.py $(m8 "$LSH") (backups .bak_S1354_*)"
T0="$(date +%s)"; restarts
c1=$(wait200 "$FPORT" /finance/healthz)
[ "$c1" = 200 ] || restore "[5/5] finance $c1 after the restart"
sleep "${NAP:-3}"; bad=$(slog | grep -iE "Traceback|NOT mounted" | head -3)
[ -z "$bad" ] || restore "[5/5] the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [5/5] restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): finance $c1 . the log clean"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_S1354_LAB_HOME_TAPS.sh --undo"
