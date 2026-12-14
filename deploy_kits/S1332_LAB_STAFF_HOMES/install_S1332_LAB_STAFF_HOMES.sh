#!/bin/bash
# install_S1332_LAB_STAFF_HOMES.sh -- S1332 (the parent, S704, 14-Dec-2026; his FINAL 12:49 IST on the LAB STAFF row of mock-up
#   M2RCeCApPEmLUaUe96GUxZ rev 10, his 'yes' 13:52): Sukhveer's and Ranjit's own home. Their login opening /portal goes to
#   /finance/mine: Aaj ka kaam . (Ranjit: NK lab / Dr Bhatia / DTH lab buttons, Subah ki list) . NK lab -- aaj (NK's data) .
#   (Sukhveer: the DTH off time sample box, Report baaki) . Meri attendance . Scan Purchase . Forms; a big Home bar on their lab pages.
#   NEEDS S1331 FIRST (bhawna_home.py is built on S1331's).
#   FILES NEW /root/finance/staff_home.py . /root/finance/bhawna_home.py e4434819 (S1331) -> TO . /root/portal/portal.py 2687878c (S1321)
#         -> TO (one block before __main__). No data, no cron. clinic-finance and clinic-portal restarted.
#   [1/5] kit sums  [2/5] the ground  [3/5] walk 14/14 (control on today's files 5/14) + S1321 21/21 + S1326 5/5 + S1331 8/9 (only its
#   VERSION line differs) on the new files  [4/5] backups, place, read back, compile  [5/5] restart both, health, the log clean.
#   DRY=1: [1]-[3].  --undo: bash /root/deploy/repo/deploy_kits/S1332_LAB_STAFF_HOMES/install_S1332_LAB_STAFF_HOMES.sh --undo
set -u
KIT="S1332_LAB_STAFF_HOMES"; KDIR="$(cd "$(dirname "$0")" && pwd)"
K1321="$KDIR/../S1321_BHAWNA_HOME"; K1326="$KDIR/../S1326_BHAWNA_NO_CKBAR"; K1331="$KDIR/../S1331_CASH_CARD_EMBED"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; PD="${PD:-$ROOT/portal}"; FDB="${FDB:-$FD/finance.db}"
SPY="${SPY:-/usr/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
FPORT="${FPORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; PPORT="${PPORT:-8099}"; PSVC="${PSVC:-clinic-portal}"
BH8="e4434819"; PO8="2687878c"
LBH="$FD/bhawna_home.py"; LSH="$FD/staff_home.py"; LPO="$PD/portal.py"
BBH="$FD/bhawna_home.py.bak_S1332_$BH8"; BPO="$PD/portal.py.bak_S1332_$PO8"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1332_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" -u "$PSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$1")/.$(basename "$1").s1332"; \cp "$2" "$t" && chmod --reference="$3" "$t" && chown --reference="$3" "$t" && mv -f "$t" "$1"; }
put_back() { local r=0
  if [ "$(m8 "$LBH")" != "$BH8" ]; then if [ "$(m8 "$BBH")" = "$BH8" ] && swap_in "$LBH" "$BBH" "$BBH" && [ "$(m8 "$LBH")" = "$BH8" ]; then say "   bhawna_home.py back: $BH8"; else say "   !! bhawna_home.py NOT back: $(m8 "$LBH")"; r=1; fi; fi
  if [ "$(m8 "$LPO")" != "$PO8" ]; then if [ "$(m8 "$BPO")" = "$PO8" ] && swap_in "$LPO" "$BPO" "$BPO" && [ "$(m8 "$LPO")" = "$PO8" ]; then say "   portal.py back: $PO8"; else say "   !! portal.py NOT back: $(m8 "$LPO")"; r=1; fi; fi
  if [ -f "$LSH" ]; then rm -f "$LSH" && say "   staff_home.py taken out" || { say "   !! staff_home.py NOT taken out"; r=1; }; fi
  [ $r = 0 ] && CHANGED=0; return $r; }
restarts() { "$SYSTEMCTL" restart "$FSVC" || true; "$SYSTEMCTL" restart "$PSVC" || true; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restarts
  say "   restarted: finance $(wait200 "$FPORT" /finance/healthz) . portal $(wait200 "$PPORT" /portal/health). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restarts; fi
  release; rm -rf "${SCR:?}"; rm -f "$FD/.bhawna_home.py.s1332" "$FD/.staff_home.py.s1332" "$PD/.portal.py.s1332"
  find "$KDIR" "$K1321" "$K1326" "$K1331" "$FD" -maxdepth 1 -name __pycache__ -newer "$KDIR/KIT_ID.txt" -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-600}" "$SPY" -W ignore -B "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  hb="$(m5 "$LBH")"; hp="$(m5 "$LPO")"
  [ "${hb:0:8}" = "$BH8" ] && [ "${hp:0:8}" = "$PO8" ] && [ ! -f "$LSH" ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  { [ "$hb" = "$(pin to/finance/bhawna_home.py)" ] || [ "${hb:0:8}" = "$BH8" ]; } && { [ "$hp" = "$(pin to/portal/portal.py)" ] || [ "${hp:0:8}" = "$PO8" ]; } \
    || stop "!! --undo: bhawna_home.py ${hb:0:8} / portal.py ${hp:0:8} are neither S1332's nor the ones before it (a later change?) - not undoing. Tell Claude."
  take_lock "--undo:" undo; CHANGED=1; put_back || { restarts; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  restarts; h1="$(wait200 "$FPORT" /finance/healthz)"; h2="$(wait200 "$PPORT" /portal/health)"; FINISHED=1; release
  [ "$h1" = 200 ] && [ "$h2" = 200 ] || { say "!! --undo: files back but finance $h1 / portal $h2 - tell Claude"; exit 1; }
  say "$KIT: UNDONE (bhawna_home.py $BH8, portal.py $PO8, staff_home.py out; finance $h1, portal $h2)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing installed"
for f in to/finance/staff_home.py to/finance/bhawna_home.py to/portal/portal.py; do [ -n "$(pin $f)" ] && [ "$(m5 $f)" = "$(pin $f)" ] || stop "!! [1/5] the kit's $f is not as built - nothing installed"; done
for k in "$K1321:walk_s1321.py" "$K1326:walk_s1326.py" "$K1331:walk_s1331.py"; do d="${k%%:*}"; w="${k#*:}"; s="$(awk -v w="$w" '$2==w{print $1}' "$d/SUMS.md5" 2>/dev/null)"
  [ -n "$s" ] && [ "$(m5 "$d/$w")" = "$s" ] || stop "!! [1/5] $w is missing or changed - nothing installed"; done
say "   [1/5] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/5] $SPY is not there - STOP. Tell Claude."
if [ "$(m5 "$LSH")" = "$(pin to/finance/staff_home.py)" ] && [ "$(m5 "$LBH")" = "$(pin to/finance/bhawna_home.py)" ] && [ "$(m5 "$LPO")" = "$(pin to/portal/portal.py)" ]; then say "$KIT: ALREADY in place - nothing to do"; exit 0; fi
[ "$(m8 "$LBH")" = "$BH8" ] || stop "!! [2/5] $LBH is $(m8 "$LBH"), not $BH8 (S1331's) - is S1331 installed? Nothing changed. Tell Claude."
[ "$(m8 "$LPO")" = "$PO8" ] || stop "!! [2/5] $LPO is $(m8 "$LPO"), not $PO8 (S1321's) - STOP. Tell Claude."
[ -e "$LSH" ] && stop "!! [2/5] $LSH already exists (not S1332's) - STOP. Tell Claude."
say "   [2/5] the ground: bhawna_home.py $BH8 . portal.py $PO8 . no staff_home.py yet"
mkdir -p "$SCR/new" "$SCR/old"
\cp -p "$KDIR/to/finance/staff_home.py" "$KDIR/to/finance/bhawna_home.py" "$KDIR/to/portal/portal.py" "$SCR/new/"
\cp -p "$LBH" "$LPO" "$SCR/old/"; \cp -p "$FD/finance_app.py" "$FD/owner_console.html" "$SCR/new/"
W="$(py "$KDIR/walk_s1332.py" "$SCR/new")"; WC="$(py "$KDIR/walk_s1332.py" "$SCR/old")"
W2="$(py "$K1321/walk_s1321.py" "$SCR/new" "$FD/petty_book.py" "$FDB")"; W3="$(py "$K1326/walk_s1326.py" "$SCR/new")"; W4="$(py "$K1331/walk_s1331.py" "$SCR/new")"
r() { echo "$1" | grep -E '^RESULT ' | tail -1; }
[ "$(r "$W")" = "RESULT S1332 14/14" ] || { echo "$W" | grep -E "^FAIL" | head -5; stop "!! [3/5] the walk: $(r "$W") - nothing installed"; }
[ "$(r "$WC")" = "RESULT S1332 5/14" ] || stop "!! [3/5] the walk's control on today's files: $(r "$WC") (must be 5/14) - nothing installed"
[ "$(r "$W2")" = "RESULT S1321 21/21" ] || { echo "$W2" | grep -E "^FAIL" | head -5; stop "!! [3/5] S1321's walk on the new files: $(r "$W2") - nothing installed"; }
[ "$(r "$W3")" = "RESULT S1326 5/5" ] || { echo "$W3" | grep -E "^FAIL" | head -5; stop "!! [3/5] S1326's walk on the new files: $(r "$W3") - nothing installed"; }
[ "$(r "$W4")" = "RESULT S1331 8/9" ] && echo "$W4" | grep -q "^FAIL W6 VERSION" || { echo "$W4" | grep -E "^FAIL" | head -5; stop "!! [3/5] S1331's walk on the new files: $(r "$W4") (must be 8/9, its VERSION line only) - nothing installed"; }
say "   [3/5] walk 14/14 (control 5/14); S1321 21/21, S1326 5/5, S1331 8/9 (VERSION only) on the new files"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/5]" install
\cp -p "$LBH" "$BBH" && chmod 600 "$BBH" && [ "$(m8 "$BBH")" = "$BH8" ] || stop "!! [4/5] the bhawna_home.py backup did not read back - nothing placed"
\cp -p "$LPO" "$BPO" && chmod 600 "$BPO" && [ "$(m8 "$BPO")" = "$PO8" ] || stop "!! [4/5] the portal.py backup did not read back - nothing placed"
CHANGED=1
swap_in "$LSH" "$SCR/new/staff_home.py" "$LBH" && [ "$(m5 "$LSH")" = "$(pin to/finance/staff_home.py)" ] || restore "[4/5] staff_home.py did not read back"
swap_in "$LBH" "$SCR/new/bhawna_home.py" "$LBH" && [ "$(m5 "$LBH")" = "$(pin to/finance/bhawna_home.py)" ] || restore "[4/5] bhawna_home.py did not read back"
swap_in "$LPO" "$SCR/new/portal.py" "$LPO" && [ "$(m5 "$LPO")" = "$(pin to/portal/portal.py)" ] || restore "[4/5] portal.py did not read back"
for f in "$LSH" "$LBH" "$LPO"; do py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$f" "$SCR/c.pyc" >/dev/null || restore "[4/5] $(basename "$f") does not compile in place"; done
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/5] forced red (rehearsal)"
say "   [4/5] placed and read back: staff_home.py $(m8 "$LSH") . bhawna_home.py $(m8 "$LBH") . portal.py $(m8 "$LPO") (backups .bak_S1332_*)"
T0="$(date +%s)"; restarts
c1=$(wait200 "$FPORT" /finance/healthz); c2=$(wait200 "$PPORT" /portal/health)
[ "$c1" = 200 ] && [ "$c2" = 200 ] || restore "[5/5] finance $c1 / portal $c2 after the restart"
sleep "${NAP:-3}"; bad=$(slog | grep -iE "Traceback|NOT mounted" | head -3)
[ -z "$bad" ] || restore "[5/5] the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [5/5] restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): finance $c1 . portal $c2 . the log clean"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_S1332_LAB_STAFF_HOMES.sh --undo"
