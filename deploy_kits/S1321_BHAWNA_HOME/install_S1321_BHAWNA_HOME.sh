#!/bin/bash
# install_S1321_BHAWNA_HOME.sh -- S1321 (the parent, S697, 14-Dec-2026; his FINAL 09:28 IST on mock-up M2RCeCApPEmLUaUe96GUxZ rev 6,
#   PROCEED 09:34). Dr Bhawna's own portal home: /finance/mine (lab . attendance . petty book . scan . Sanjeevni cash) -- her login
#   opening /portal goes there; 'All my tiles' (/portal?tiles=1) is the old home. A fixed green 'Portal home' bar on the pages she
#   opens in the finance app. The lab tile reads NK Pathology's route when NK builds it ("Lab data coming" until then).
#   FILES  NEW /root/finance/bhawna_home.py . /root/finance/finance_app.py 21bfc135 -> TO (one mount block after S1280's)
#          . /root/portal/portal.py cde93b06 -> TO (one block before __main__). Both TOs remade here from the live bytes by make_s1321.py.
#   No data, no cron. clinic-finance and clinic-portal restarted.
#   [1/5] kit sums  [2/5] the ground  [3/5] the TOs remade from the live bytes; the walk green on them (the live finance.db READ
#   ONLY for its live-shape check), its control red on today's files  [4/5] backups, place, read back, compile  [5/5] restarts,
#   health, /finance/mine behind the front gate, the logs clean. DRY=1: [1]-[3] only.
#   --undo: bash /root/deploy/repo/deploy_kits/S1321_BHAWNA_HOME/install_S1321_BHAWNA_HOME.sh --undo
#   OFF without undo: touch /root/finance/_off/S1321 (her old home back at once; no restart).
set -u
KIT="S1321_BHAWNA_HOME"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; PD="${PD:-$ROOT/portal}"; FDB="${FDB:-$FD/finance.db}"
SPY="${SPY:-/usr/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
FPORT="${FPORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; PPORT="${PPORT:-8099}"; PSVC="${PSVC:-clinic-portal}"
FA8="21bfc135"; PO8="cde93b06"
LFA="$FD/finance_app.py"; LPO="$PD/portal.py"; LBH="$FD/bhawna_home.py"
BFA="$FD/finance_app.py.bak_S1321_$FA8"; BPO="$PD/portal.py.bak_S1321_$PO8"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1321_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" -u "$PSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$1")/.$(basename "$1").s1321"; \cp "$2" "$t" && { [ -f "$1" ] && chmod --reference="$1" "$t" && chown --reference="$1" "$t" || chmod 644 "$t"; } && mv -f "$t" "$1"; }
put_back() { local r=0
  if [ "$(m8 "$LFA")" != "$FA8" ]; then if [ "$(m8 "$BFA")" = "$FA8" ] && swap_in "$LFA" "$BFA" && [ "$(m8 "$LFA")" = "$FA8" ]; then say "   finance_app.py back: $FA8"; else say "   !! finance_app.py NOT back: $(m8 "$LFA")"; r=1; fi; fi
  if [ "$(m8 "$LPO")" != "$PO8" ]; then if [ "$(m8 "$BPO")" = "$PO8" ] && swap_in "$LPO" "$BPO" && [ "$(m8 "$LPO")" = "$PO8" ]; then say "   portal.py back: $PO8"; else say "   !! portal.py NOT back: $(m8 "$LPO")"; r=1; fi; fi
  if [ -f "$LBH" ]; then mv -f "$LBH" "$FD/.bhawna_home.py.s1321_removed" && say "   bhawna_home.py taken out (kept as .bhawna_home.py.s1321_removed)"; fi
  [ "$r" = 0 ] && CHANGED=0; return "$r"; }
restarts() { "$SYSTEMCTL" restart "$FSVC" || true; "$SYSTEMCTL" restart "$PSVC" || true; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restarts
  say "   restarted: finance $(wait200 "$FPORT" /finance/healthz) . portal $(wait200 "$PPORT" /portal/health). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restarts; fi
  release; rm -rf "${SCR:?}"; rm -f "$FD/.finance_app.py.s1321" "$PD/.portal.py.s1321" "$FD/.bhawna_home.py.s1321"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-600}" "$SPY" -W ignore -B "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  [ "$(m8 "$LFA")" = "$FA8" ] && [ "$(m8 "$LPO")" = "$PO8" ] && [ ! -f "$LBH" ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  for p in "$FA8:$LFA:to/finance/finance_app.py" "$PO8:$LPO:to/portal/portal.py"; do o="${p%%:*}"; r="${p#*:}"; f="${r%%:*}"; k="${r#*:}"; h="$(m5 "$f")"
    [ "${h:0:8}" = "$o" ] || [ "$h" = "$(pin "$k")" ] || stop "!! --undo: $(basename "$f") ${h:0:8} is neither S1321's nor the one before it (a later change?) - not undoing. Tell Claude."; done
  [ ! -f "$LBH" ] || [ "$(m5 "$LBH")" = "$(pin to/finance/bhawna_home.py)" ] || stop "!! --undo: bhawna_home.py is not S1321's (a later change?) - not undoing. Tell Claude."
  take_lock "--undo:" undo; CHANGED=1; put_back || { CHANGED=0; restarts; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  restarts; h1="$(wait200 "$FPORT" /finance/healthz)"; h2="$(wait200 "$PPORT" /portal/health)"; FINISHED=1; release
  [ "$h1" = 200 ] && [ "$h2" = 200 ] || { say "!! --undo: files back but finance $h1 / portal $h2 after the restart - tell Claude"; exit 1; }
  say "$KIT: UNDONE (finance_app.py $FA8, portal.py $PO8, bhawna_home.py out; finance $h1, portal $h2)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing installed"
for f in to/finance/bhawna_home.py to/portal/portal.py; do   # finance_app.py's TO is only a pin: its test lines carry numbers the publish gate refuses
  [ -n "$(pin "$f")" ] && [ "$(m5 "$f")" = "$(pin "$f")" ] || stop "!! [1/5] the kit's $f is not as built - nothing installed"; done
[ -n "$(pin to/finance/finance_app.py)" ] || stop "!! [1/5] no pin for finance_app.py in TO_PINS.md5 - nothing installed"
say "   [1/5] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/5] $SPY is not there - STOP. Tell Claude."
if [ "$(m5 "$LFA")" = "$(pin to/finance/finance_app.py)" ] && [ "$(m5 "$LPO")" = "$(pin to/portal/portal.py)" ] && [ "$(m5 "$LBH")" = "$(pin to/finance/bhawna_home.py)" ]; then
  say "$KIT: ALREADY in place - nothing to do"; exit 0; fi
[ "$(m8 "$LFA")" = "$FA8" ] || stop "!! [2/5] $LFA is $(m8 "$LFA"), not $FA8 - it changed after this kit was built: STOP. Tell Claude."
[ "$(m8 "$LPO")" = "$PO8" ] || stop "!! [2/5] $LPO is $(m8 "$LPO"), not $PO8 - it changed after this kit was built: STOP. Tell Claude."
[ -f "$LBH" ] && stop "!! [2/5] $LBH is already there (not this kit's) - STOP. Tell Claude."
[ -f "$FD/petty_book.py" ] && [ -f "$FD/darpan_kal.py" ] || stop "!! [2/5] petty_book.py / darpan_kal.py not in $FD - STOP. Tell Claude."
say "   [2/5] the ground: finance_app.py $FA8 . portal.py $PO8 . no bhawna_home.py yet"
mkdir -p "$SCR/new" "$SCR/old"
py "$KDIR/make_s1321.py" finance "$LFA" "$SCR/new/finance_app.py" > "$SCR/m1.txt" || { cat "$SCR/m1.txt"; stop "!! [3/5] make_s1321.py refused finance_app.py - nothing installed"; }
py "$KDIR/make_s1321.py" portal "$LPO" "$SCR/new/portal.py" > "$SCR/m2.txt" || { cat "$SCR/m2.txt"; stop "!! [3/5] make_s1321.py refused portal.py - nothing installed"; }
[ "$(m5 "$SCR/new/finance_app.py")" = "$(pin to/finance/finance_app.py)" ] || stop "!! [3/5] finance_app.py remade from the live bytes is not the kit's TO - nothing installed"
[ "$(m5 "$SCR/new/portal.py")" = "$(pin to/portal/portal.py)" ] || stop "!! [3/5] portal.py remade from the live bytes is not the kit's TO - nothing installed"
\cp -p "$KDIR/to/finance/bhawna_home.py" "$SCR/new/bhawna_home.py"; \cp -p "$LFA" "$LPO" "$SCR/old/"
W="$(py "$KDIR/walk_s1321.py" "$SCR/new" "$FD/petty_book.py" "$FDB")"; WC="$(py "$KDIR/walk_s1321.py" "$SCR/old" "$FD/petty_book.py" "$FDB")"
WL="$(echo "$W" | grep -E '^RESULT ' | tail -1)"; CL="$(echo "$WC" | grep -E '^RESULT ' | tail -1)"
[ "$WL" = "RESULT S1321 21/21" ] || { echo "$W" | grep -E "^FAIL|Error" | head -8 | cut -c1-220; stop "!! [3/5] the walk: ${WL:-no result} - nothing installed. Send a photo to Claude."; }
[ "$CL" = "RESULT S1321 0/14" ] || { echo "$WC" | tail -3 | cut -c1-200; stop "!! [3/5] the walk's control on today's files: ${CL:-no result} (must be 0/14) - nothing installed"; }
say "   [3/5] the TOs remade from the live bytes; walk 21/21 (live shape on finance.db, read only), its control on today's files 0/14"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/5]" install
\cp -p "$LFA" "$BFA" && chmod 600 "$BFA" && [ "$(m8 "$BFA")" = "$FA8" ] || stop "!! [4/5] the finance_app.py backup did not read back - nothing placed"
\cp -p "$LPO" "$BPO" && chmod 600 "$BPO" && [ "$(m8 "$BPO")" = "$PO8" ] || stop "!! [4/5] the portal.py backup did not read back - nothing placed"
CHANGED=1
swap_in "$LBH" "$SCR/new/bhawna_home.py" && [ "$(m5 "$LBH")" = "$(pin to/finance/bhawna_home.py)" ] || restore "[4/5] bhawna_home.py did not read back"
swap_in "$LFA" "$SCR/new/finance_app.py" && [ "$(m5 "$LFA")" = "$(pin to/finance/finance_app.py)" ] || restore "[4/5] finance_app.py did not read back"
swap_in "$LPO" "$SCR/new/portal.py" && [ "$(m5 "$LPO")" = "$(pin to/portal/portal.py)" ] || restore "[4/5] portal.py did not read back"
for f in "$LBH" "$LFA" "$LPO"; do
  py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$f" "$SCR/c.pyc" >/dev/null || restore "[4/5] $(basename "$f") does not compile in place"; done
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/5] forced red (rehearsal)"
say "   [4/5] placed and read back: bhawna_home.py $(m8 "$LBH") . finance_app.py $(m8 "$LFA") . portal.py $(m8 "$LPO") (backups .bak_S1321_*)"
T0="$(date +%s)"; "$SYSTEMCTL" restart "$FSVC" || restore "[5/5] the finance restart"; "$SYSTEMCTL" restart "$PSVC" || restore "[5/5] the portal restart"
c1=$(wait200 "$FPORT" /finance/healthz); [ "$c1" = 200 ] || restore "[5/5] finance healthz $c1 after the restart"
c2=$(wait200 "$PPORT" /portal/health); [ "$c2" = 200 ] || restore "[5/5] portal health $c2 after the restart"
d1=$(door "$FPORT" /finance/mine); case "$d1" in 302|401|403) ;; *) restore "[5/5] /finance/mine answered $d1 without a login (expected the front gate)";; esac
d2=$(door "$PPORT" /portal); case "$d2" in 200|302) ;; *) restore "[5/5] /portal answered $d2 without a login";; esac
sleep "${NAP:-3}"; bad=$(slog | grep -iE "Traceback|bhawna_home NOT mounted" | head -3)
[ -z "$bad" ] || restore "[5/5] the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [5/5] $FSVC + $PSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): finance $c1 . portal $c2 . /finance/mine $d1 behind the front gate . /portal $d2 . the logs clean"
say "$KIT: INSTALLED. Her home: https://followup.dr-manoj.in/finance/mine . Off at once: touch /root/finance/_off/S1321 . Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_S1321_BHAWNA_HOME.sh --undo"
