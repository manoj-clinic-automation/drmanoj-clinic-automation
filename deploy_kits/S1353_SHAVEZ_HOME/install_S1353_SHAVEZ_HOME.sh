#!/bin/bash
# install_S1353_SHAVEZ_HOME.sh -- S1353 (the parent, S710, 15-Dec-2026; his FINAL 16:40 IST 14-Dec on mock-up M2RCeCApPEmLUaUe96GUxZ,
#   boards ShavezLaptop v7 / ShavezMobile / ShavezInner*, D1423; his 'Yes, build now' 15-Dec): Shavez's own home. His login opening
#   /portal goes to /finance/mine: the Check karein strip . Subah / Aaj / Mahine side by side . My Call Console (net missed) . slips,
#   IPD, online booking . the NK Pathology row . Docterz & clinic day / Sanjeevni / Assets & papers / Staff lines. A sticky
#   '<- Portal' bar and an 'Upar' button on the finance and portal pages he opens.
#   FILES NEW /root/finance/shavez_home.py . /root/finance/staff_home.py 0da754c3 (S1332) -> TO . /root/portal/portal.py f6aa5cf2 (S1332)
#         -> remade from its LIVE bytes by make_s1353.py (one block before __main__; F-2170: the kit carries only its pin).
#   No data, no cron. clinic-finance and clinic-portal restarted. Off: /root/finance/_off/S1353 (his tile home, no bar).
#   [1/5] kit sums  [2/5] the ground  [3/5] walk 16/16 (control 5/15) + S1332 13/14 (S6 only) + S1321 19/21 (W4, W6b only: both
#   used 'shavez' as the other login) + S1326 5/5 + S1331 8/9 (W6 VERSION only) on the new files  [4/5] backups, place, read back,
#   compile  [5/5] restart both, health, the log clean.
#   DRY=1: [1]-[3].  --undo: bash /root/deploy/repo/deploy_kits/S1353_SHAVEZ_HOME/install_S1353_SHAVEZ_HOME.sh --undo
set -u
KIT="S1353_SHAVEZ_HOME"; KDIR="$(cd "$(dirname "$0")" && pwd)"
K1321="$KDIR/../S1321_BHAWNA_HOME"; K1326="$KDIR/../S1326_BHAWNA_NO_CKBAR"; K1331="$KDIR/../S1331_CASH_CARD_EMBED"; K1332="$KDIR/../S1332_LAB_STAFF_HOMES"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; PD="${PD:-$ROOT/portal}"; FDB="${FDB:-$FD/finance.db}"
SPY="${SPY:-/usr/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
FPORT="${FPORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; PPORT="${PPORT:-8099}"; PSVC="${PSVC:-clinic-portal}"
SH8="0da754c3"; PO8="f6aa5cf2"
LSH="$FD/staff_home.py"; LSV="$FD/shavez_home.py"; LPO="$PD/portal.py"
BSH="$FD/staff_home.py.bak_S1353_$SH8"; BPO="$PD/portal.py.bak_S1353_$PO8"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1353_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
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
swap_in() { local t="$(dirname "$1")/.$(basename "$1").s1353"; \cp "$2" "$t" && chmod --reference="$3" "$t" && chown --reference="$3" "$t" && mv -f "$t" "$1"; }
put_back() { local r=0
  if [ "$(m8 "$LSH")" != "$SH8" ]; then if [ "$(m8 "$BSH")" = "$SH8" ] && swap_in "$LSH" "$BSH" "$BSH" && [ "$(m8 "$LSH")" = "$SH8" ]; then say "   staff_home.py back: $SH8"; else say "   !! staff_home.py NOT back: $(m8 "$LSH")"; r=1; fi; fi
  if [ "$(m8 "$LPO")" != "$PO8" ]; then if [ "$(m8 "$BPO")" = "$PO8" ] && swap_in "$LPO" "$BPO" "$BPO" && [ "$(m8 "$LPO")" = "$PO8" ]; then say "   portal.py back: $PO8"; else say "   !! portal.py NOT back: $(m8 "$LPO")"; r=1; fi; fi
  if [ -f "$LSV" ]; then rm -f "$LSV" && say "   shavez_home.py taken out" || { say "   !! shavez_home.py NOT taken out"; r=1; }; fi
  [ $r = 0 ] && CHANGED=0; return $r; }
restarts() { "$SYSTEMCTL" restart "$FSVC" || true; "$SYSTEMCTL" restart "$PSVC" || true; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restarts
  say "   restarted: finance $(wait200 "$FPORT" /finance/healthz) . portal $(wait200 "$PPORT" /portal/health). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restarts; fi
  release; rm -rf "${SCR:?}"; rm -f "$FD/.staff_home.py.s1353" "$FD/.shavez_home.py.s1353" "$PD/.portal.py.s1353"
  find "$KDIR" "$K1321" "$K1326" "$K1331" "$K1332" "$FD" -maxdepth 1 -name __pycache__ -newer "$KDIR/KIT_ID.txt" -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-600}" "$SPY" -W ignore -B "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  hs="$(m5 "$LSH")"; hp="$(m5 "$LPO")"
  [ "${hs:0:8}" = "$SH8" ] && [ "${hp:0:8}" = "$PO8" ] && [ ! -f "$LSV" ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  { [ "$hs" = "$(pin to/finance/staff_home.py)" ] || [ "${hs:0:8}" = "$SH8" ]; } && { [ "$hp" = "$(pin to/portal/portal.py)" ] || [ "${hp:0:8}" = "$PO8" ]; } \
    || stop "!! --undo: staff_home.py ${hs:0:8} / portal.py ${hp:0:8} are neither S1353's nor the ones before it (a later change?) - not undoing. Tell Claude."
  take_lock "--undo:" undo; CHANGED=1; put_back || { restarts; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  restarts; h1="$(wait200 "$FPORT" /finance/healthz)"; h2="$(wait200 "$PPORT" /portal/health)"; FINISHED=1; release
  [ "$h1" = 200 ] && [ "$h2" = 200 ] || { say "!! --undo: files back but finance $h1 / portal $h2 - tell Claude"; exit 1; }
  say "$KIT: UNDONE (staff_home.py $SH8, portal.py $PO8, shavez_home.py out; finance $h1, portal $h2)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing installed"
for f in to/finance/staff_home.py to/finance/shavez_home.py; do [ -n "$(pin $f)" ] && [ "$(m5 $f)" = "$(pin $f)" ] || stop "!! [1/5] the kit's $f is not as built - nothing installed"; done
[ -n "$(pin to/portal/portal.py)" ] || stop "!! [1/5] no portal.py pin - nothing installed"
for k in "$K1321:walk_s1321.py" "$K1326:walk_s1326.py" "$K1331:walk_s1331.py" "$K1332:walk_s1332.py"; do d="${k%%:*}"; w="${k#*:}"; s="$(awk -v w="$w" '$2==w{print $1}' "$d/SUMS.md5" 2>/dev/null)"
  [ -n "$s" ] && [ "$(m5 "$d/$w")" = "$s" ] || stop "!! [1/5] $w is missing or changed - nothing installed"; done
say "   [1/5] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/5] $SPY is not there - STOP. Tell Claude."
if [ "$(m5 "$LSH")" = "$(pin to/finance/staff_home.py)" ] && [ "$(m5 "$LSV")" = "$(pin to/finance/shavez_home.py)" ] && [ "$(m5 "$LPO")" = "$(pin to/portal/portal.py)" ]; then say "$KIT: ALREADY in place - nothing to do"; exit 0; fi
[ "$(m8 "$LSH")" = "$SH8" ] || stop "!! [2/5] $LSH is $(m8 "$LSH"), not $SH8 (S1332's) - STOP. Nothing changed. Tell Claude."
[ "$(m8 "$LPO")" = "$PO8" ] || stop "!! [2/5] $LPO is $(m8 "$LPO"), not $PO8 (S1332's) - STOP. Nothing changed. Tell Claude."
[ -e "$LSV" ] && stop "!! [2/5] $LSV already exists (not S1353's) - STOP. Tell Claude."
say "   [2/5] the ground: staff_home.py $SH8 . portal.py $PO8 . no shavez_home.py yet"
mkdir -p "$SCR/new" "$SCR/old"
\cp -p "$KDIR/to/finance/staff_home.py" "$KDIR/to/finance/shavez_home.py" "$FD/bhawna_home.py" "$FD/finance_app.py" "$FD/owner_console.html" "$SCR/new/"
\cp -p "$LSH" "$FD/bhawna_home.py" "$LPO" "$FD/finance_app.py" "$FD/owner_console.html" "$SCR/old/"
NP="$(py "$KDIR/make_s1353.py" "$LPO" "$KDIR/portal_block_S1353.txt" "$SCR/new/portal.py" | tail -1)"
[ "$NP" = "$(pin to/portal/portal.py)" ] || stop "!! [3/5] portal.py remade from the live bytes is $NP, not the pin - nothing installed"
W="$(py "$KDIR/walk_s1353.py" "$SCR/new")"; WC="$(py "$KDIR/walk_s1353.py" "$SCR/old")"
W1="$(py "$K1332/walk_s1332.py" "$SCR/new")"; W2="$(py "$K1321/walk_s1321.py" "$SCR/new" "$FD/petty_book.py" "$FDB")"
W3="$(py "$K1326/walk_s1326.py" "$SCR/new")"; W4="$(py "$K1331/walk_s1331.py" "$SCR/new")"
r() { echo "$1" | grep -E '^RESULT ' | tail -1; }
fl() { echo "$1" | grep -E '^FAIL ' | awk '{print $2}' | tr '\n' ' ' | sed 's/ $//'; }
[ "$(r "$W")" = "RESULT S1353 16/16" ] || { echo "$W" | grep -E "^FAIL" | head -5; stop "!! [3/5] the walk: $(r "$W") - nothing installed"; }
[ "$(r "$WC")" = "RESULT S1353 5/15" ] || stop "!! [3/5] the walk's control on today's files: $(r "$WC") (must be 5/15) - nothing installed"
[ "$(r "$W1")" = "RESULT S1332 13/14" ] && [ "$(fl "$W1")" = "S6" ] || { echo "$W1" | grep -E "^FAIL" | head -5; stop "!! [3/5] S1332's walk on the new files: $(r "$W1") (must be 13/14, S6 only) - nothing installed"; }
[ "$(r "$W2")" = "RESULT S1321 19/21" ] && [ "$(fl "$W2")" = "W4 W6b" ] || { echo "$W2" | grep -E "^FAIL" | head -5; stop "!! [3/5] S1321's walk on the new files: $(r "$W2") (must be 19/21, W4 W6b only) - nothing installed"; }
[ "$(r "$W3")" = "RESULT S1326 5/5" ] || { echo "$W3" | grep -E "^FAIL" | head -5; stop "!! [3/5] S1326's walk on the new files: $(r "$W3") - nothing installed"; }
[ "$(r "$W4")" = "RESULT S1331 8/9" ] && [ "$(fl "$W4")" = "W6" ] || { echo "$W4" | grep -E "^FAIL" | head -5; stop "!! [3/5] S1331's walk on the new files: $(r "$W4") (must be 8/9, W6 VERSION only) - nothing installed"; }
say "   [3/5] walk 16/16 (control 5/15); S1332 13/14 (S6), S1321 19/21 (W4 W6b), S1326 5/5, S1331 8/9 (W6) on the new files"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/5]" install
\cp -p "$LSH" "$BSH" && chmod 600 "$BSH" && [ "$(m8 "$BSH")" = "$SH8" ] || stop "!! [4/5] the staff_home.py backup did not read back - nothing placed"
\cp -p "$LPO" "$BPO" && chmod 600 "$BPO" && [ "$(m8 "$BPO")" = "$PO8" ] || stop "!! [4/5] the portal.py backup did not read back - nothing placed"
CHANGED=1
swap_in "$LSV" "$SCR/new/shavez_home.py" "$LSH" && [ "$(m5 "$LSV")" = "$(pin to/finance/shavez_home.py)" ] || restore "[4/5] shavez_home.py did not read back"
swap_in "$LSH" "$SCR/new/staff_home.py" "$LSH" && [ "$(m5 "$LSH")" = "$(pin to/finance/staff_home.py)" ] || restore "[4/5] staff_home.py did not read back"
swap_in "$LPO" "$SCR/new/portal.py" "$LPO" && [ "$(m5 "$LPO")" = "$(pin to/portal/portal.py)" ] || restore "[4/5] portal.py did not read back"
for f in "$LSV" "$LSH" "$LPO"; do py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$f" "$SCR/c.pyc" >/dev/null || restore "[4/5] $(basename "$f") does not compile in place"; done
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/5] forced red (rehearsal)"
say "   [4/5] placed and read back: shavez_home.py $(m8 "$LSV") . staff_home.py $(m8 "$LSH") . portal.py $(m8 "$LPO") (backups .bak_S1353_*)"
T0="$(date +%s)"; restarts
c1=$(wait200 "$FPORT" /finance/healthz); c2=$(wait200 "$PPORT" /portal/health)
[ "$c1" = 200 ] && [ "$c2" = 200 ] || restore "[5/5] finance $c1 / portal $c2 after the restart"
sleep "${NAP:-3}"; bad=$(slog | grep -iE "Traceback|NOT mounted" | head -3)
[ -z "$bad" ] || restore "[5/5] the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [5/5] restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): finance $c1 . portal $c2 . the log clean"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_S1353_SHAVEZ_HOME.sh --undo"
