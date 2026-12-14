#!/bin/bash
# install_S1335_ADVANCES_PAGE.sh -- S1335 (the parent, S704, 14-Dec-2026; his FINAL 15:03 IST on mock-up 7wQcypNMGtY7ri5oDXY4Cm):
#   the Staff Ledger's Advances page, one person at a time -- recent advances first with Change repayment / Cancel, Loan A (principal +
#   interest, principal left, this year's months, Skip) and Loan B below, cleared ones folded. 'All' keeps the old page (?view=all).
#   FILES NEW /root/ledger_advances.py . /root/staff_ledger.py 864e99aa (S996) -> TO (one block in /advances). No data. staff-ledger restarted.
#   [1/5] kit sums  [2/5] the ground  [3/5] walk 14/14 (control 0/1) + the live shape READ ONLY  [4/5] backup, place, read back, compile
#   [5/5] restart, the login page 200, the log clean. DRY=1: [1]-[3].  Off: touch /root/staff_ledger/_off_S1335 (the old page, no restart).
#   --undo: bash /root/deploy/repo/deploy_kits/S1335_ADVANCES_PAGE/install_S1335_ADVANCES_PAGE.sh --undo
set -u
KIT="S1335_ADVANCES_PAGE"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; LDIR="${LEDGER_DIR:-$ROOT/staff_ledger}"
SPY="${SPY:-/root/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
LPORT="${LPORT:-8043}"; LSVC="${LSVC:-staff-ledger}"; FROM8="864e99aa"
LSL="$ROOT/staff_ledger.py"; LLA="$ROOT/ledger_advances.py"; BAK="$ROOT/staff_ledger.py.bak_S1335_$FROM8"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1335_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$LSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$1")/.$(basename "$1").s1335"; \cp "$2" "$t" && chmod --reference="$3" "$t" && chown --reference="$3" "$t" && mv -f "$t" "$1"; }
put_back() { local r=0
  if [ "$(m8 "$LSL")" != "$FROM8" ]; then if [ "$(m8 "$BAK")" = "$FROM8" ] && swap_in "$LSL" "$BAK" "$BAK" && [ "$(m8 "$LSL")" = "$FROM8" ]; then say "   staff_ledger.py back: $FROM8"; else say "   !! staff_ledger.py NOT back: $(m8 "$LSL")"; r=1; fi; fi
  if [ -f "$LLA" ]; then rm -f "$LLA" && say "   ledger_advances.py taken out" || { say "   !! ledger_advances.py NOT taken out"; r=1; }; fi
  [ $r = 0 ] && CHANGED=0; return $r; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; "$SYSTEMCTL" restart "$LSVC" || true
  say "   restarted: ledger login $(wait200 "$LPORT" /ledger/login). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; "$SYSTEMCTL" restart "$LSVC" || true; fi
  release; rm -rf "${SCR:?}"; rm -f "$ROOT/.staff_ledger.py.s1335" "$ROOT/.ledger_advances.py.s1335"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-600}" "$SPY" -W ignore -B "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  h="$(m5 "$LSL")"
  [ "${h:0:8}" = "$FROM8" ] && [ ! -f "$LLA" ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  { [ "$h" = "$(pin to/staff_ledger.py)" ] || [ "${h:0:8}" = "$FROM8" ]; } || stop "!! --undo: staff_ledger.py ${h:0:8} is neither S1335's nor the one before it (a later change?) - not undoing. Tell Claude."
  take_lock "--undo:" undo; CHANGED=1; put_back || { "$SYSTEMCTL" restart "$LSVC" || true; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  "$SYSTEMCTL" restart "$LSVC" || { release; say "!! --undo: the restart failed - tell Claude"; exit 1; }
  c="$(wait200 "$LPORT" /ledger/login)"; FINISHED=1; release
  [ "$c" = 200 ] || { say "!! --undo: the files are back but the ledger answered $c - tell Claude"; exit 1; }
  say "$KIT: UNDONE (staff_ledger.py back to $FROM8, ledger_advances.py out; ledger $c)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing installed"
for f in to/staff_ledger.py to/ledger_advances.py; do [ -n "$(pin $f)" ] && [ "$(m5 $f)" = "$(pin $f)" ] || stop "!! [1/5] the kit's $f is not as built - nothing installed"; done
say "   [1/5] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/5] $SPY is not there - STOP. Tell Claude."
[ "$(m5 "$LSL")" = "$(pin to/staff_ledger.py)" ] && [ "$(m5 "$LLA")" = "$(pin to/ledger_advances.py)" ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
[ "$(m8 "$LSL")" = "$FROM8" ] || stop "!! [2/5] $LSL is $(m8 "$LSL"), not $FROM8 - STOP. Tell Claude."
[ -e "$LLA" ] && stop "!! [2/5] $LLA already exists (not S1335's) - STOP. Tell Claude."
[ -f "$LDIR/ledger.jsonl" ] || stop "!! [2/5] the ledger is missing - STOP. Tell Claude."
say "   [2/5] the ground: staff_ledger.py $FROM8 . no ledger_advances.py yet"
mkdir -p "$SCR/new" "$SCR/old"; \cp -p "$KDIR/to/staff_ledger.py" "$KDIR/to/ledger_advances.py" "$SCR/new/"; \cp -p "$LSL" "$SCR/old/"
W="$(py "$KDIR/walk_s1335.py" "$SCR/new")"; WC="$(py "$KDIR/walk_s1335.py" "$SCR/old")"; LV="$(LEDGER_DIR="$LDIR" py "$KDIR/live_s1335.py" "$SCR/new")"
r() { echo "$1" | grep -E "^$2" | tail -1; }
[ "$(r "$W" RESULT)" = "RESULT S1335 14/14" ] || { echo "$W" | grep -E "^FAIL" | head -5; stop "!! [3/5] the walk: $(r "$W" RESULT) - nothing installed"; }
[ "$(r "$WC" RESULT)" = "RESULT S1335 0/1" ] || stop "!! [3/5] the walk's control on today's file: $(r "$WC" RESULT) (must be 0/1) - nothing installed"
[ "$(r "$LV" LIVE)" = "LIVE S1335: 4/4" ] || { echo "$LV" | grep -E "^FAIL|fault" | head -5; stop "!! [3/5] the live shape: $(r "$LV" LIVE) - nothing installed"; }
say "   [3/5] walk 14/14 (control 0/1); live shape 4/4 (read only)"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/5]" install
\cp -p "$LSL" "$BAK" && chmod 600 "$BAK" && [ "$(m8 "$BAK")" = "$FROM8" ] || stop "!! [4/5] the backup did not read back - nothing placed"
CHANGED=1
swap_in "$LLA" "$SCR/new/ledger_advances.py" "$LSL" && [ "$(m5 "$LLA")" = "$(pin to/ledger_advances.py)" ] || restore "[4/5] ledger_advances.py did not read back"
swap_in "$LSL" "$SCR/new/staff_ledger.py" "$LSL" && [ "$(m5 "$LSL")" = "$(pin to/staff_ledger.py)" ] || restore "[4/5] staff_ledger.py did not read back"
for f in "$LLA" "$LSL"; do py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$f" "$SCR/c.pyc" >/dev/null || restore "[4/5] $(basename "$f") does not compile in place"; done
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/5] forced red (rehearsal)"
say "   [4/5] placed and read back: ledger_advances.py $(m8 "$LLA") . staff_ledger.py $(m8 "$LSL") (backup $(basename "$BAK"))"
T0="$(date +%s)"; "$SYSTEMCTL" restart "$LSVC" || restore "[5/5] the restart"
c1=$(wait200 "$LPORT" /ledger/login); [ "$c1" = 200 ] || restore "[5/5] the ledger's login page answered $c1 after the restart"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback|S1335 advances page failed" | head -3)
[ -z "$bad" ] || restore "[5/5] the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [5/5] $LSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): ledger login $c1 . the log clean"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_S1335_ADVANCES_PAGE.sh --undo"
