#!/bin/bash
# install_S1675_STAFF_HOME_LINKS.sh -- S1675 (the parent, S792, 26-Dec-2026; the login walk's calibrated run + NK S790's answer).
#   /root/finance/staff_home.py 3d960d72 -> TO: the Centres / DTH row and the DTH card are sent only to the logins who see them
#   (Sukhveer's home no longer carries /finance/lab/c and /finance/lab/dth; Sandeep's and Surendra's no /finance/lab/c).
#   /root/finance/shavez_home.py 1577f02b -> TO: his NK 'Balance baaki' link starts at /finance/lab/r/balance (his own tab).
#   What each person sees is unchanged.
#   [1/6] kit sums  [2/6] the ground  [3/6] walk_s1675 green, the live files red  [4/6] backup, place, read back, compile
#   [5/6] clinic-finance restarted, healthz 200  [6/6] the placed pages rendered on the box: the walk again.  Red: both put back.
#   DRY=1: [1]-[3].  --undo: bash /root/deploy/repo/deploy_kits/S1675_STAFF_HOME_LINKS/install_S1675_STAFF_HOME_LINKS.sh --undo
set -u
KIT="S1675_STAFF_HOME_LINKS"; KDIR="$(cd "$(dirname "$0")" && pwd)"
FD="${FD:-/root/finance}"; PY="${PY:-/root/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
UNIT="${UNIT:-clinic-finance}"; HZ="${HZ:-http://127.0.0.1:8106/finance/healthz}"
NAMES="staff_home.py shavez_home.py"
from_of() { case "$1" in staff_home.py) echo 3d960d72;; shavez_home.py) echo 1577f02b;; esac; }
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1675_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0
pin() { awk -v n="$1" '$2==n{print $1}' "$KDIR/TO_PINS.md5"; }
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$3")/.$(basename "$3").s1675"; \cp "$1" "$t" && chmod --reference="$2" "$t" && chown --reference="$2" "$t" && mv -f "$t" "$3"; }
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout 300 "$PY" -W ignore -B "$@" 2>&1); }
restart() { [ -n "${NO_RESTART:-}" ] && return 0; systemctl restart "$UNIT" || return 1
  for i in $(seq 1 30); do [ "$(curl -s -o /dev/null -w '%{http_code}' "$HZ")" = 200 ] && return 0; sleep 1; done; return 1; }
put_back() { local ok=0 n f b
  for n in $NAMES; do f="$FD/$n"; b="$f.bak_S1675_$(from_of $n)"
    [ "$(m8 "$f")" = "$(from_of $n)" ] && continue
    if [ "$(m8 "$b")" = "$(from_of $n)" ] && swap_in "$b" "$b" "$f" && [ "$(m8 "$f")" = "$(from_of $n)" ]; then say "   $n back: $(from_of $n)"; else say "   !! $n NOT back: $(m8 "$f")"; ok=1; fi
  done
  restart || { say "   !! $UNIT did not answer after the put-back"; ok=1; }
  [ "$ok" = 0 ] && CHANGED=0; return $ok; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; say "   Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; fi
  release; rm -rf "${SCR:?}"; for n in $NAMES; do rm -f "$FD/.$n.s1675"; done; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
trap 'say "!! interrupted"; exit 1' INT TERM HUP
allgreen() { local r; r="$(echo "$1" | grep -E '^RESULT ' | tail -1)"; [ -n "$r" ] || return 1
  echo "$r" | awk '{split($3,a,"/"); exit !(a[1]==a[2] && a[2]>0)}'; }

if [ "${1:-}" = "--undo" ]; then
  n=0; for x in $NAMES; do [ "$(m8 "$FD/$x")" = "$(from_of $x)" ] || n=1; done
  [ "$n" = 0 ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  for x in $NAMES; do [ "$(m8 "$FD/$x")" = "$(from_of $x)" ] || [ "$(m8 "$FD/$x.bak_S1675_$(from_of $x)")" = "$(from_of $x)" ] || stop "!! --undo: the backup of $x is not $(from_of $x) - not undoing. Tell Claude."; done
  take_lock "--undo:" undo; CHANGED=1; put_back || { release; say "!! --undo incomplete - tell Claude"; exit 1; }
  FINISHED=1; release; say "$KIT: UNDONE (both files back; $UNIT restarted)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/6] KIT_ID.txt names another kit - nothing installed"
for n in $NAMES; do [ "$(m5 "to/$n")" = "$(pin $n)" ] || stop "!! [1/6] to/$n is not as built - nothing installed"; done
say "   [1/6] kit sums ok"
[ -x "$PY" ] || stop "!! [2/6] $PY is not there - STOP. Tell Claude."
done_n=0; for n in $NAMES; do [ "$(m5 "$FD/$n")" = "$(pin $n)" ] && done_n=$((done_n+1)); done
[ "$done_n" = 2 ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
for n in $NAMES; do [ "$(m8 "$FD/$n")" = "$(from_of $n)" ] || stop "!! [2/6] $FD/$n is $(m8 "$FD/$n"), not $(from_of $n) - it changed after this kit was built. Nothing changed. Tell Claude."; done
say "   [2/6] the ground: staff_home.py 3d960d72 . shavez_home.py 1577f02b"
mkdir -p "$SCR/new" && \cp "$KDIR/to/staff_home.py" "$KDIR/to/shavez_home.py" "$SCR/new/"
for n in $NAMES; do py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$SCR/new/$n" "$SCR/c.pyc" >/dev/null || stop "!! [3/6] $n does not compile here - nothing installed"; done
if [ -n "${WALK_CMD:-}" ]; then W="$($WALK_CMD new)"; WC="$($WALK_CMD old)"; else
  W="$(py "$KDIR/walk_s1675.py" "$SCR/new" "$FD")"; WC="$(py "$KDIR/walk_s1675.py" "$FD" "$FD")"; fi
allgreen "$W" || { echo "$W" | grep FAIL | head -5 | cut -c1-200; stop "!! [3/6] walk_s1675 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/6] the control (walk_s1675 on the live files) did not go red - nothing installed"
say "   [3/6] $(echo "$W" | grep '^RESULT' | tail -1) on the new files; the live files red"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }
take_lock "[4/6]" install
mkdir -p "$SCR/ref"
for n in $NAMES; do f="$FD/$n"; b="$f.bak_S1675_$(from_of $n)"
  \cp -p "$f" "$b" && chmod 600 "$b" && [ "$(m8 "$b")" = "$(from_of $n)" ] && \cp "$f" "$SCR/ref/$n" || stop "!! [4/6] the backup of $n did not read back - nothing placed"; done
\cp "$FD/home_foot.py" "$SCR/ref/" 2>/dev/null
CHANGED=1
for n in $NAMES; do swap_in "$KDIR/to/$n" "$FD/$n" "$FD/$n" && [ "$(m5 "$FD/$n")" = "$(pin $n)" ] || restore "[4/6] $n did not read back"; done
for n in $NAMES; do py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$FD/$n" "$SCR/c.pyc" >/dev/null || restore "[4/6] $n does not compile in place"; done
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
say "   [4/6] placed and read back: staff_home.py $(m8 "$FD/staff_home.py") . shavez_home.py $(m8 "$FD/shavez_home.py") (backups .bak_S1675_*)"
restart || restore "[5/6] $UNIT did not answer 200 at $HZ after the restart"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/6] forced red (rehearsal)"
say "   [5/6] $UNIT restarted; healthz 200"
if [ -n "${WALK_CMD:-}" ]; then W2="$($WALK_CMD new)"; else W2="$(py "$KDIR/walk_s1675.py" "$FD" "$SCR/ref")"; fi
allgreen "$W2" || restore "[6/6] the placed pages: $(echo "$W2" | grep FAIL | head -1 | cut -c1-160)"
[ "${FORCE_RED_AT:-}" = "6" ] && restore "[6/6] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [6/6] the placed pages on the box: $(echo "$W2" | grep '^RESULT' | tail -1)"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
