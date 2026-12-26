#!/bin/bash
# install_S1661_OWNER_NO_POPUPS.sh -- S1661 (the parent, S788, 26-Dec-2026; his 'start 1' 12:20). The yes/no, type-a-word and notice boxes his
#   Claude-app browser cannot answer are answered inside HIS pages (login manoj): a yellow bar at the foot -- 'Yes, go ahead' / Cancel, or a text
#   box with OK -- and the house's two taps on the same button. Staff screens are not touched. A box asked outside a tap keeps the browser's own.
#   /root/portal/home_frame.py 7f777afd -> TO (dialogs() in after(): finance -- with Sanjeevni's and NK's pages he opens --, portal, register)
#   /root/staff_ledger.py 03f59f0d (S1657) -> TO (one after_request through home_frame.dialogs)
#   [1/5] kit sums  [2/5] the ground  [3/5] walk_s1661 green, the live home_frame red; the ledger's selftest walk on the new ledger file
#   [4/5] backup, place, read back, compile  [5/5] finance, portal, register and the ledger restarted (seconds each), health, the logs.
#   Switch: touch /root/finance/_off/S1661 (the pages as before, no restart).   DRY=1: [1]-[3].
#   --undo: bash /root/deploy/repo/deploy_kits/S1661_OWNER_NO_POPUPS/install_S1661_OWNER_NO_POPUPS.sh --undo
set -u
KIT="S1661_OWNER_NO_POPUPS"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; SPY="${SPY:-$ROOT/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
K57="${K57:-/root/deploy/repo/deploy_kits/S1657_LEDGER_SELFTEST_ADVANCES}"
SVCS="${SVCS:-clinic-finance:8106:/finance/healthz clinic-portal:8099:/portal/health staff-register:8044:/register/login staff-ledger:8043:/ledger/login}"
NAMES="home_frame.py staff_ledger.py"
path_of() { case "$1" in home_frame.py) echo "$ROOT/portal/home_frame.py";; staff_ledger.py) echo "$ROOT/staff_ledger.py";; esac; }
from_of() { case "$1" in home_frame.py) echo 7f777afd;; staff_ledger.py) echo 03f59f0d;; esac; }
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1661_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else for s in $SVCS; do journalctl -u "${s%%:*}" --since "@$T0" --no-pager 2>/dev/null; done; fi; }
wait2() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); case "$h" in 200|302) break;; esac; done; echo "$h"; }
healths() { local o="" s n p u; for s in $SVCS; do n="${s%%:*}"; p="${s#*:}"; u="${p#*:}"; p="${p%%:*}"; o="$o $n $(wait2 "$p" "$u")"; done; echo "${o# }"; }
restarts() { local s; for s in $SVCS; do "$SYSTEMCTL" restart "${s%%:*}" || true; done; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$3")/.$(basename "$3").s1661"; \cp "$1" "$t" && chmod --reference="$2" "$t" && chown --reference="$2" "$t" && mv -f "$t" "$3"; }
put_back() { local okk=0 n p f
  for n in $NAMES; do p="$(path_of "$n")"; f="$(from_of "$n")"; [ "$(m8 "$p")" = "$f" ] && continue
    if [ "$(m8 "$p.bak_S1661_$f")" = "$f" ] && swap_in "$p.bak_S1661_$f" "$p.bak_S1661_$f" "$p" && [ "$(m8 "$p")" = "$f" ]; then say "   $n back: $f"
    else say "   !! $n NOT back: $(m8 "$p")"; okk=1; fi; done
  [ "$okk" = 0 ] && CHANGED=0; return $okk; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restarts; say "   restarted: $(healths). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restarts; fi
  release; rm -rf "${SCR:?}"; for n in $NAMES; do p="$(path_of "$n")"; rm -f "$(dirname "$p")/.$n.s1661"; done
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
trap 'say "!! interrupted"; exit 1' INT TERM HUP
allgreen() { local r; r="$(echo "$1" | grep -E '^RESULT ' | tail -1)"; [ -n "$r" ] || return 1      # no RESULT line is never green (F-2459)
  echo "$r" | awk '{split($3,a,"/"); exit !(a[1]==a[2] && a[2]>0)}'; }
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-1200}" "$SPY" -W ignore -B "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  n_in=0; for n in $NAMES; do [ "$(m8 "$(path_of "$n")")" = "$(from_of "$n")" ] || n_in=1; done
  [ "$n_in" = 0 ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  for n in $NAMES; do p="$(path_of "$n")"; f="$(from_of "$n")"; [ "$(m8 "$p")" = "$f" ] || [ "$(m8 "$p.bak_S1661_$f")" = "$f" ] || stop "!! --undo: the backup of $n is not $f - not undoing. Tell Claude."; done
  take_lock "--undo:" undo; CHANGED=1
  put_back || { restarts; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  restarts; HH="$(healths)"; FINISHED=1; release; say "$KIT: UNDONE (home_frame.py 7f777afd . staff_ledger.py 03f59f0d back; $HH)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing installed"
for n in $NAMES; do [ -n "$(pin "$n")" ] && [ "$(m5 "$KDIR/to/$n")" = "$(pin "$n")" ] || stop "!! [1/5] to/$n is not as built - nothing installed"; done
say "   [1/5] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/5] $SPY is not there - STOP. Tell Claude."
all_in=1; for n in $NAMES; do [ "$(m5 "$(path_of "$n")")" = "$(pin "$n")" ] || all_in=0; done
[ "$all_in" = 1 ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
for n in $NAMES; do p="$(path_of "$n")"; [ "$(m8 "$p")" = "$(from_of "$n")" ] || stop "!! [2/5] $p is $(m8 "$p"), not $(from_of "$n") - it changed after this kit was built. Nothing changed. Tell Claude."; done
say "   [2/5] the ground: home_frame.py 7f777afd . staff_ledger.py 03f59f0d"
for n in $NAMES; do py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$KDIR/to/$n" "$SCR/c.pyc" >/dev/null || stop "!! [3/5] to/$n does not compile here - nothing installed"; done
W="$(py "$KDIR/walk_s1661.py" "$KDIR/to/home_frame.py")"; WC="$(py "$KDIR/walk_s1661.py" "$(path_of home_frame.py)")"
allgreen "$W" || { echo "$W" | grep -E "FAIL" | head -4 | cut -c1-200; stop "!! [3/5] walk_s1661 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/5] the control (walk_s1661 on the live home_frame) did not go red - nothing installed"
R57="(the ledger's walk not found)"
if [ -f "$K57/walk_s1657.py" ]; then
  W57="$(HOME_FRAME="$KDIR/to/home_frame.py" py "$K57/walk_s1657.py" "$KDIR/to/staff_ledger.py" "$ROOT/ledger_advances.py")"
  allgreen "$W57" || { echo "$W57" | grep FAIL | head -3 | cut -c1-200; stop "!! [3/5] the ledger's selftest walk is not green on the new ledger file - nothing installed"; }
  R57="ledger $(echo "$W57" | grep '^RESULT' | tail -1 | awk '{print $3}')"; fi
say "   [3/5] $(echo "$W" | grep '^RESULT' | tail -1)$(echo "$W" | grep -q 'no node/jsdom' && echo ' (no jsdom here: the page script walked at the build, 11/11)'); control $(echo "$WC" | grep '^RESULT' | tail -1 | awk '{print $3}') (red); $R57"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/5]" install
for n in $NAMES; do p="$(path_of "$n")"; f="$(from_of "$n")"
  \cp -p "$p" "$p.bak_S1661_$f" && chmod 600 "$p.bak_S1661_$f" && [ "$(m8 "$p.bak_S1661_$f")" = "$f" ] || stop "!! [4/5] the backup of $n did not read back - nothing placed"; done
CHANGED=1
for n in $NAMES; do p="$(path_of "$n")"
  swap_in "$KDIR/to/$n" "$p" "$p" && [ "$(m5 "$p")" = "$(pin "$n")" ] || restore "[4/5] $n did not read back"
  py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$p" "$SCR/c.pyc" >/dev/null || restore "[4/5] $n does not compile in place"; done
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/5] forced red (rehearsal)"
say "   [4/5] placed and read back: home_frame.py $(m8 "$(path_of home_frame.py)") . staff_ledger.py $(m8 "$(path_of staff_ledger.py)")"
T0="$(date +%s)"; restarts; HH="$(healths)"
echo "$HH" | grep -qE " (000|5[0-9][0-9]|404)( |$)" && restore "[5/5] after the restarts: $HH"
sleep "${NAP:-3}"
bad=$(slog | grep -iE "Traceback|home_frame NOT loaded|dialogs NOT loaded" | head -3)
[ -z "$bad" ] || restore "[5/5] a service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [5/5] restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): $HH . the logs clean"
say "   Switch: touch /root/finance/_off/S1661 (your pages as before, no restart)"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
