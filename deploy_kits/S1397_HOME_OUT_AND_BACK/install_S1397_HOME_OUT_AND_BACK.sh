#!/bin/bash
# install_S1397_HOME_OUT_AND_BACK.sh -- S1397 (the parent, S717, 15-Dec-2026; his 20:49 and 20:53): Log out on every new home, the way back from the old
#   tiles, the tile 'Labmate activity' for him and Dr Bhawna, the way back on the register (Dr Bhawna) and the Staff Ledger.
#   NEW /root/finance/home_foot.py . /root/portal/portal.py . /root/finance/shavez_home.py, staff_home.py, bhawna_home.py . /root/staff_register/staff_register.py .
#   /root/staff_ledger.py -- the six made on this box from their LIVE bytes (make_s1397.py). No data, no cron, no grants. Four services restarted.
#   [1/5] kit sums  [2/5] the ground  [3/5] made as built; walk 12/12 (control 3/12), made-up sign-ins  [4/5] backups, place, read back, compile
#   [5/5] restart, health, log.   DRY=1: [1]-[3].
#   --undo: bash /root/deploy/repo/deploy_kits/S1397_HOME_OUT_AND_BACK/install_S1397_HOME_OUT_AND_BACK.sh --undo
set -u
KIT="S1397_HOME_OUT_AND_BACK"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; PD="${PD:-$ROOT/portal}"
SPY="${SPY:-$ROOT/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
FPORT="${FPORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; RPORT="${RPORT:-8099}"; RSVC="${RSVC:-clinic-portal}"
NEWF="$FD/home_foot.py"; GPORT="${GPORT:-8044}"; GSVC="${GSVC:-staff-register}"; LPORT="${LPORT:-8043}"; LSVC="${LSVC:-staff-ledger}"
FILES="$PD/portal.py:eb401c8f $FD/shavez_home.py:7c0cac54 $FD/staff_home.py:89a8ec97 $FD/bhawna_home.py:46d2a679 $ROOT/staff_register/staff_register.py:23cf63eb $ROOT/staff_ledger.py:529a5092"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1397_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
pin() { awk -v f="$(basename "$1")" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" -u "$RSVC" -u "$GSVC" -u "$LSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
tmpn() { echo "$(dirname "$1")/.$(basename "$1").s1397"; }
swap_in() { local t; t="$(tmpn "$1")"; \cp "$2" "$t" && chmod --reference="$3" "$t" && chown --reference="$3" "$t" && mv -f "$t" "$1"; }
put_back() { local r=0 e f p b
  for e in $FILES; do f="${e%:*}"; p="${e##*:}"; b="$f.bak_S1397_$p"; [ "$(m8 "$f")" = "$p" ] && continue
    if [ "$(m8 "$b")" = "$p" ] && swap_in "$f" "$b" "$b" && [ "$(m8 "$f")" = "$p" ]; then say "   $(basename "$f") back: $p"; else say "   !! $(basename "$f") NOT back: $(m8 "$f")"; r=1; fi; done
  if [ $r = 0 ] && [ "$(m5 "$NEWF")" = "$(pin "$NEWF")" ]; then rm -f "${NEWF:?}"; say "   home_foot.py taken away"; fi
  [ $r = 0 ] && CHANGED=0; return $r; }
restarts() { local x; for x in "$FSVC" "$RSVC" "$GSVC" "$LSVC"; do "$SYSTEMCTL" restart "$x" || true; done; }
healths() { echo "finance $(wait200 "$FPORT" /finance/healthz) . portal $(wait200 "$RPORT" /portal/health) . register $(wait200 "$GPORT" /register/login) . ledger $(wait200 "$LPORT" /ledger/login)"; }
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
    [ "${h:0:8}" = "$p" ] || [ "$h" = "$(pin "$f")" ] || stop "!! --undo: $(basename "$f") is ${h:0:8}, neither S1397's nor the one before it - not undoing. Tell Claude."; done
  [ $same = 1 ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  take_lock "--undo:" undo; CHANGED=1; put_back || { restarts; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  restarts; H="$(healths)"; FINISHED=1; release
  echo "$H" | grep -qE "(finance|portal|register|ledger) [^2]" && { say "!! --undo: files back but $H - tell Claude"; exit 1; }
  say "$KIT: UNDONE (the files back; $H)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing installed"
[ "$(m5 "$KDIR/home_foot.py")" = "$(pin home_foot.py)" ] || stop "!! [1/5] home_foot.py is not as pinned - nothing installed"
for e in $FILES; do [ -n "$(pin "${e%:*}")" ] || stop "!! [1/5] no pin for ${e%:*} - nothing installed"; done
say "   [1/5] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/5] $SPY is not there - STOP. Tell Claude."
all=1; [ "$(m5 "$NEWF")" = "$(pin "$NEWF")" ] || all=0; for e in $FILES; do [ "$(m5 "${e%:*}")" = "$(pin "${e%:*}")" ] || all=0; done
[ $all = 1 ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
for e in $FILES; do f="${e%:*}"; [ "$(m8 "$f")" = "${e##*:}" ] || stop "!! [2/5] $(basename "$f") is $(m8 "$f"), not ${e##*:} - it changed after this kit was built. Nothing changed. Tell Claude."; done
[ "$(m5 "$NEWF")" = ABSENT ] || [ "$(m5 "$NEWF")" = "$(pin "$NEWF")" ] || stop "!! [2/5] another home_foot.py is there - nothing changed. Tell Claude."
say "   [2/5] the ground: the six files at their pins"
mkdir -p "$SCR/new" "$SCR/old" "$SCR/src" "$SCR/out"
for e in $FILES; do \cp -p "${e%:*}" "$SCR/old/"; done; \cp -p "$SCR"/old/* "$SCR/new/"; \cp "$KDIR/home_foot.py" "$SCR/new/"
for e in $FILES; do \cp -p "${e%:*}" "$SCR/src/"; done
py "$KDIR/make_s1397.py" "$SCR/src" "$SCR/out" >/dev/null
for e in $FILES; do f="$(basename "${e%:*}")"; [ "$(m5 "$SCR/out/$f")" = "$(pin "$f")" ] || stop "!! [3/5] $f could not be made as built - nothing installed"; \cp "$SCR/out/$f" "$SCR/new/$f"; done
W="$(py "$KDIR/walk_s1397.py" "$SCR/new" "$PD")"; WC="$(py "$KDIR/walk_s1397.py" "$SCR/old" "$PD")"
r() { echo "$1" | grep -E '^RESULT ' | tail -1; }
[ "$(r "$W")" = "RESULT S1397 12/12" ] || { echo "$W" | grep -E "^FAIL|Error" | head -5 | cut -c1-200; stop "!! [3/5] the walk: $(r "$W") - nothing installed. Send a photo of this screen to Claude."; }
[ "$(r "$WC")" = "RESULT S1397 3/12" ] || stop "!! [3/5] the walk's control on today's files: $(r "$WC") (must be 3/12) - nothing installed. Send a photo of this screen to Claude."
say "   [3/5] made as built; walk 12/12 (control 3/12)"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/5]" install
for e in $FILES; do f="${e%:*}"; p="${e##*:}"; b="$f.bak_S1397_$p"; \cp -p "$f" "$b" && chmod 600 "$b" && [ "$(m8 "$b")" = "$p" ] || stop "!! [4/5] the $(basename "$f") backup did not read back - nothing placed"; done
CHANGED=1
swap_in "$NEWF" "$KDIR/home_foot.py" "$FD/shavez_home.py" && [ "$(m5 "$NEWF")" = "$(pin "$NEWF")" ] || restore "[4/5] home_foot.py did not read back"
for e in $FILES; do f="${e%:*}"; n="$(basename "$f")"; swap_in "$f" "$SCR/new/$n" "$f" && [ "$(m5 "$f")" = "$(pin "$n")" ] || restore "[4/5] $n did not read back"
  case "$n" in *.py) :;; *) continue;; esac
  py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$f" "$SCR/c.pyc" >/dev/null || restore "[4/5] $n does not compile in place"; done
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/5] forced red (rehearsal)"
say "   [4/5] placed and read back: $(for e in $FILES; do printf '%s %s . ' "$(basename "${e%:*}")" "$(m8 "${e%:*}")"; done)(backups .bak_S1397_*)"
T0="$(date +%s)"; restarts; H="$(healths)"
echo "$H" | grep -qE "(finance|portal|register|ledger) [^2]" && restore "[5/5] after the restart: $H"
sleep "${NAP:-3}"; bad=$(slog | grep -iE "Traceback|NOT mounted|portal S1397" | head -3)
[ -z "$bad" ] || restore "[5/5] the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [5/5] restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): $H . the log clean"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
