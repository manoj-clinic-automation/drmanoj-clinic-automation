#!/bin/bash
# install_S1319_TAX_PAID_GUARD.sh -- S1319 (the parent, S697, 14-Dec-2026; his report 07:59 IST: in the HUF's card a double click
#   marked the 15-Mar instalment paid as well as 15-Dec, and no 'saved' was seen on the laptop).
#   His income tax page: 'Save as paid' greys and reads 'Saving...', then 'Saved ✓ -- this instalment is marked paid' in the card,
#   and cannot fire twice; an instalment whose month has not opened yet is saved only on a second, deliberate press; every
#   'paid ✓' cell of the four-date strip carries a two-tap 'undo'. (The wrong 15-Mar mark was already undone from his login.)
#   FILES  /root/finance/income_tax.py d6618c64 (S1294's TO) -> TO (six exact pieces; remade here from the live bytes by make_s1319.py)
#   No data, no cron change. clinic-finance restarted.
#   [1/5] kit sums  [2/5] the ground  [3/5] the TO remade from the live bytes; the walk green (S1280's own walk 24/24 inside it), its
#   control red on today's file  [4/5] backup, place, read back, compile  [5/5] restart, health, the page answers, the log clean, a dry
#   daily run. DRY=1: [1]-[3] only.   --undo: bash /root/deploy/repo/deploy_kits/S1319_TAX_PAID_GUARD/install_S1319_TAX_PAID_GUARD.sh --undo
set -u
KIT="S1319_TAX_PAID_GUARD"; KDIR="$(cd "$(dirname "$0")" && pwd)"; K1280="$KDIR/../S1280_INCOME_TAX_PAGE"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; FDB="${FDB:-$FD/finance.db}"
SPY="${SPY:-/usr/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
FPORT="${FPORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; FROM8="d6618c64"
LIVE="$FD/income_tax.py"; BAK="$FD/income_tax.py.bak_S1319_$FROM8"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1319_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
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
swap_in() { local t="$(dirname "$1")/.$(basename "$1").s1319"; \cp "$2" "$t" && chmod --reference="$1" "$t" && chown --reference="$1" "$t" && mv -f "$t" "$1"; }
put_back() { [ "$(m8 "$LIVE")" = "$FROM8" ] && { CHANGED=0; return 0; }
  if [ "$(m8 "$BAK")" = "$FROM8" ] && swap_in "$LIVE" "$BAK" && [ "$(m8 "$LIVE")" = "$FROM8" ]; then say "   income_tax.py back: $FROM8"; CHANGED=0; return 0; fi
  say "   !! income_tax.py NOT back: $(m8 "$LIVE")"; return 1; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; "$SYSTEMCTL" restart "$FSVC" || true
  say "   restarted: finance $(wait200 "$FPORT" /finance/healthz). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; "$SYSTEMCTL" restart "$FSVC" || true; fi
  release; rm -rf "${SCR:?}"; rm -f "$FD/.income_tax.py.s1319"; find "$KDIR" "$K1280" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-600}" "$SPY" -W ignore -B "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  h="$(m5 "$LIVE")"
  [ "${h:0:8}" = "$FROM8" ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  [ "$h" = "$(pin to/finance/income_tax.py)" ] || stop "!! --undo: income_tax.py ${h:0:8} is neither S1319's nor the one before it (a later change?) - not undoing. Tell Claude."
  take_lock "--undo:" undo; CHANGED=1; put_back || { CHANGED=0; "$SYSTEMCTL" restart "$FSVC" || true; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  "$SYSTEMCTL" restart "$FSVC" || { release; say "!! --undo: the restart failed - tell Claude"; exit 1; }
  h1="$(wait200 "$FPORT" /finance/healthz)"; FINISHED=1; release
  [ "$h1" = 200 ] || { say "!! --undo: income_tax.py is back ($FROM8) but finance answered $h1 after the restart - tell Claude"; exit 1; }
  say "$KIT: UNDONE (income_tax.py back to $FROM8; finance $h1)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing installed"
[ -n "$(pin to/finance/income_tax.py)" ] && [ "$(m5 to/finance/income_tax.py)" = "$(pin to/finance/income_tax.py)" ] || stop "!! [1/5] the kit's income_tax.py is not as built - nothing installed"
W1280="$(awk '$2=="walk_s1280.py" || $2=="./walk_s1280.py"{print $1}' "$K1280/SUMS.md5" 2>/dev/null)"
[ -n "$W1280" ] && [ "$(m5 "$K1280/walk_s1280.py")" = "$W1280" ] || stop "!! [1/5] S1280's walk ($K1280/walk_s1280.py) is missing or not as S1280 shipped it - nothing installed"
say "   [1/5] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/5] $SPY is not there - STOP. Tell Claude."
[ "$(m5 "$LIVE")" = "$(pin to/finance/income_tax.py)" ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
[ "$(m8 "$LIVE")" = "$FROM8" ] || stop "!! [2/5] $LIVE is $(m8 "$LIVE"), not $FROM8 (S1294's) - it changed after this kit was built: STOP. Tell Claude."
[ -f "$FD/reception_phone_queue.py" ] || stop "!! [2/5] $FD/reception_phone_queue.py (Sanjeevni's S1261 door) is not there - STOP. Tell Claude."
say "   [2/5] the ground: income_tax.py $FROM8 (S1294's)"
mkdir -p "$SCR/new" "$SCR/old"
py "$KDIR/make_s1319.py" "$LIVE" "$SCR/new/income_tax.py" > "$SCR/make.txt" || { cat "$SCR/make.txt"; stop "!! [3/5] make_s1319.py refused the live file - nothing installed"; }
[ "$(m5 "$SCR/new/income_tax.py")" = "$(pin to/finance/income_tax.py)" ] || stop "!! [3/5] income_tax.py remade from the live bytes is not the kit's TO - nothing installed"
\cp -p "$LIVE" "$SCR/old/income_tax.py"
W="$(py "$KDIR/walk_s1319.py" "$SCR/new" "$K1280" "$FD/reception_phone_queue.py")"; WC="$(py "$KDIR/walk_s1319.py" "$SCR/old" "$K1280" "$FD/reception_phone_queue.py")"
WL="$(echo "$W" | grep -E '^RESULT ' | tail -1)"; CL="$(echo "$WC" | grep -E '^RESULT ' | tail -1)"
[ "$WL" = "RESULT S1319 10/10" ] || { echo "$W" | grep -E "^FAIL|Error" | head -8 | cut -c1-220; stop "!! [3/5] the walk: ${WL:-no result} - nothing installed. Send a photo to Claude."; }
[ "$CL" = "RESULT S1319 5/10" ] || { echo "$WC" | tail -3 | cut -c1-200; stop "!! [3/5] the walk's control on today's file: ${CL:-no result} (must be 5/10) - nothing installed"; }
say "   [3/5] the TO remade from the live bytes; walk 10/10 (S1280's own walk 24/24 inside it), its control on today's file 5/10"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/5]" install
\cp -p "$LIVE" "$BAK" && chmod 600 "$BAK" && [ "$(m8 "$BAK")" = "$FROM8" ] || stop "!! [4/5] the backup did not read back - nothing placed"
CHANGED=1
swap_in "$LIVE" "$SCR/new/income_tax.py" && [ "$(m5 "$LIVE")" = "$(pin to/finance/income_tax.py)" ] || restore "[4/5] income_tax.py did not read back"
py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$LIVE" "$SCR/c.pyc" >/dev/null || restore "[4/5] income_tax.py does not compile in place"
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/5] forced red (rehearsal)"
say "   [4/5] placed and read back: income_tax.py $(m8 "$LIVE") (backup $(basename "$BAK"))"
T0="$(date +%s)"; "$SYSTEMCTL" restart "$FSVC" || restore "[5/5] the restart"
c1=$(wait200 "$FPORT" /finance/healthz); [ "$c1" = 200 ] || restore "[5/5] finance healthz $c1 after the restart"
d1=$(door "$FPORT" /finance/packs/tax); case "$d1" in 200|302|401|403) ;; *) restore "[5/5] the page answered $d1 without a login (expected the front gate)";; esac
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback|income_tax NOT mounted" | head -3)
[ -z "$bad" ] || restore "[5/5] the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
DR="$(cd "$FD" && PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout 120 "$SPY" -W ignore -B income_tax.py --daily --dry --db "$FDB" 2>&1 | tail -1)"
echo "$DR" | grep -q "^TAX S1280 20" || restore "[5/5] the dry daily run did not answer: $(echo "$DR" | cut -c1-160)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [5/5] $FSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): finance $c1 . the page $d1 behind the front gate . the log clean . a dry daily run (nothing sent): $DR"
say "$KIT: INSTALLED. His page: https://followup.dr-manoj.in/finance/packs/tax . Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_S1319_TAX_PAID_GUARD.sh --undo"
