#!/bin/bash
# install_S1331_CASH_CARD_EMBED.sh -- S1331 (the parent, S704, 14-Dec-2026; his 13:52 'add sanjivni new card also'): Sanjeevni's own
#   cash card (kit S1328, /finance/darpan/kal/card) embedded on Dr Bhawna's home (in place of the 'Sanjeevni cash -- receive' tile) and
#   on his console (in place of the Needs-you line 'Darpan's cash not marked received'; the line comes back if the card does not load).
#   FILES /root/finance/bhawna_home.py 0cc1643c (S1326) -> TO . /root/finance/owner_console.html b4ce267f (S1272) -> TO. No data, no cron.
#   [1/5] kit sums  [2/5] the ground  [3/5] walk 9/9 (control on today's files 1/9) + S1321's walk 21/21 + S1326's 5/5 on the new module
#   [4/5] backups, place, read back, compile  [5/5] restart, health, the card's door behind the front gate, the log clean. DRY=1: [1]-[3].
#   --undo: bash /root/deploy/repo/deploy_kits/S1331_CASH_CARD_EMBED/install_S1331_CASH_CARD_EMBED.sh --undo
set -u
KIT="S1331_CASH_CARD_EMBED"; KDIR="$(cd "$(dirname "$0")" && pwd)"; K1321="$KDIR/../S1321_BHAWNA_HOME"; K1326="$KDIR/../S1326_BHAWNA_NO_CKBAR"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; PD="${PD:-$ROOT/portal}"; FDB="${FDB:-$FD/finance.db}"
SPY="${SPY:-/usr/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
FPORT="${FPORT:-8106}"; FSVC="${FSVC:-clinic-finance}"
F1="bhawna_home.py"; F2="owner_console.html"; FROM1="0cc1643c"; FROM2="b4ce267f"
BAK1="$FD/$F1.bak_S1331_$FROM1"; BAK2="$FD/$F2.bak_S1331_$FROM2"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1331_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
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
swap_in() { local t="$(dirname "$1")/.$(basename "$1").s1331"; \cp "$2" "$t" && chmod --reference="$1" "$t" && chown --reference="$1" "$t" && mv -f "$t" "$1"; }
back1() { local L="$1" B="$2" F="$3"; [ "$(m8 "$L")" = "$F" ] && return 0
  if [ "$(m8 "$B")" = "$F" ] && swap_in "$L" "$B" && [ "$(m8 "$L")" = "$F" ]; then say "   $(basename "$L") back: $F"; return 0; fi
  say "   !! $(basename "$L") NOT back: $(m8 "$L")"; return 1; }
put_back() { local r=0; back1 "$FD/$F1" "$BAK1" "$FROM1" || r=1; back1 "$FD/$F2" "$BAK2" "$FROM2" || r=1; [ $r = 0 ] && CHANGED=0; return $r; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; "$SYSTEMCTL" restart "$FSVC" || true
  say "   restarted: finance $(wait200 "$FPORT" /finance/healthz). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; "$SYSTEMCTL" restart "$FSVC" || true; fi
  release; rm -rf "${SCR:?}"; rm -f "$FD/.$F1.s1331" "$FD/.$F2.s1331"; find "$KDIR" "$K1321" "$K1326" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-600}" "$SPY" -W ignore -B "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  h1="$(m5 "$FD/$F1")"; h2="$(m5 "$FD/$F2")"
  [ "${h1:0:8}" = "$FROM1" ] && [ "${h2:0:8}" = "$FROM2" ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  { [ "$h1" = "$(pin to/finance/$F1)" ] || [ "${h1:0:8}" = "$FROM1" ]; } && { [ "$h2" = "$(pin to/finance/$F2)" ] || [ "${h2:0:8}" = "$FROM2" ]; } \
    || stop "!! --undo: the live files ($F1 ${h1:0:8}, $F2 ${h2:0:8}) are neither S1331's nor the ones before it (a later change?) - not undoing. Tell Claude."
  take_lock "--undo:" undo; CHANGED=1; put_back || { "$SYSTEMCTL" restart "$FSVC" || true; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  "$SYSTEMCTL" restart "$FSVC" || { release; say "!! --undo: the restart failed - tell Claude"; exit 1; }
  c="$(wait200 "$FPORT" /finance/healthz)"; FINISHED=1; release
  [ "$c" = 200 ] || { say "!! --undo: the files are back but finance answered $c - tell Claude"; exit 1; }
  say "$KIT: UNDONE ($F1 back to $FROM1, $F2 back to $FROM2; finance $c)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing installed"
for f in to/finance/$F1 to/finance/$F2; do [ -n "$(pin $f)" ] && [ "$(m5 $f)" = "$(pin $f)" ] || stop "!! [1/5] the kit's $f is not as built - nothing installed"; done
W21="$(awk '$2=="walk_s1321.py"{print $1}' "$K1321/SUMS.md5" 2>/dev/null)"; W26="$(awk '$2=="walk_s1326.py"{print $1}' "$K1326/SUMS.md5" 2>/dev/null)"
[ -n "$W21" ] && [ "$(m5 "$K1321/walk_s1321.py")" = "$W21" ] || stop "!! [1/5] S1321's walk is missing or changed - nothing installed"
[ -n "$W26" ] && [ "$(m5 "$K1326/walk_s1326.py")" = "$W26" ] || stop "!! [1/5] S1326's walk is missing or changed - nothing installed"
say "   [1/5] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/5] $SPY is not there - STOP. Tell Claude."
[ "$(m5 "$FD/$F1")" = "$(pin to/finance/$F1)" ] && [ "$(m5 "$FD/$F2")" = "$(pin to/finance/$F2)" ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
[ "$(m8 "$FD/$F1")" = "$FROM1" ] || stop "!! [2/5] $FD/$F1 is $(m8 "$FD/$F1"), not $FROM1 (S1326's) - STOP. Tell Claude."
[ "$(m8 "$FD/$F2")" = "$FROM2" ] || stop "!! [2/5] $FD/$F2 is $(m8 "$FD/$F2"), not $FROM2 (S1272's) - STOP. Tell Claude."
say "   [2/5] the ground: $F1 $FROM1 . $F2 $FROM2"
mkdir -p "$SCR/new" "$SCR/old"; \cp -p "$KDIR/to/finance/$F1" "$KDIR/to/finance/$F2" "$SCR/new/"; \cp -p "$FD/$F1" "$FD/$F2" "$SCR/old/"
\cp -p "$FD/finance_app.py" "$PD/portal.py" "$SCR/new/"
W="$(py "$KDIR/walk_s1331.py" "$SCR/new")"; WC="$(py "$KDIR/walk_s1331.py" "$SCR/old")"
W2="$(py "$K1321/walk_s1321.py" "$SCR/new" "$FD/petty_book.py" "$FDB")"; W3="$(py "$K1326/walk_s1326.py" "$SCR/new")"
WL="$(echo "$W" | grep -E '^RESULT ' | tail -1)"; CL="$(echo "$WC" | grep -E '^RESULT ' | tail -1)"
W2L="$(echo "$W2" | grep -E '^RESULT ' | tail -1)"; W3L="$(echo "$W3" | grep -E '^RESULT ' | tail -1)"
[ "$WL" = "RESULT S1331 9/9" ] || { echo "$W" | grep -E "^FAIL" | head -5; stop "!! [3/5] the walk: ${WL:-no result} - nothing installed"; }
[ "$CL" = "RESULT S1331 1/9" ] || stop "!! [3/5] the walk's control on today's files: ${CL:-no result} (must be 1/9) - nothing installed"
[ "$W2L" = "RESULT S1321 21/21" ] || { echo "$W2" | grep -E "^FAIL" | head -5; stop "!! [3/5] S1321's walk on the new module: ${W2L:-no result} - nothing installed"; }
[ "$W3L" = "RESULT S1326 5/5" ] || { echo "$W3" | grep -E "^FAIL" | head -5; stop "!! [3/5] S1326's walk on the new module: ${W3L:-no result} - nothing installed"; }
say "   [3/5] walk 9/9 (control on today's files 1/9); S1321's walk 21/21 and S1326's 5/5 on the new module"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/5]" install
\cp -p "$FD/$F1" "$BAK1" && chmod 600 "$BAK1" && [ "$(m8 "$BAK1")" = "$FROM1" ] || stop "!! [4/5] the $F1 backup did not read back - nothing placed"
\cp -p "$FD/$F2" "$BAK2" && chmod 600 "$BAK2" && [ "$(m8 "$BAK2")" = "$FROM2" ] || stop "!! [4/5] the $F2 backup did not read back - nothing placed"
CHANGED=1
swap_in "$FD/$F1" "$SCR/new/$F1" && [ "$(m5 "$FD/$F1")" = "$(pin to/finance/$F1)" ] || restore "[4/5] $F1 did not read back"
swap_in "$FD/$F2" "$SCR/new/$F2" && [ "$(m5 "$FD/$F2")" = "$(pin to/finance/$F2)" ] || restore "[4/5] $F2 did not read back"
py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$FD/$F1" "$SCR/c.pyc" >/dev/null || restore "[4/5] $F1 does not compile in place"
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/5] forced red (rehearsal)"
say "   [4/5] placed and read back: $F1 $(m8 "$FD/$F1") . $F2 $(m8 "$FD/$F2") (backups .bak_S1331_*)"
T0="$(date +%s)"; "$SYSTEMCTL" restart "$FSVC" || restore "[5/5] the restart"
c1=$(wait200 "$FPORT" /finance/healthz); [ "$c1" = 200 ] || restore "[5/5] finance healthz $c1 after the restart"
d1=$(door "$FPORT" /finance/mine); case "$d1" in 302|401|403) ;; *) restore "[5/5] her home answered $d1 without a login (expected the front gate)";; esac
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback|bhawna_home NOT mounted" | head -3)
[ -z "$bad" ] || restore "[5/5] the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [5/5] $FSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): finance $c1 . her home $d1 behind the front gate . the log clean"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_S1331_CASH_CARD_EMBED.sh --undo"
