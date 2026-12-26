#!/bin/bash
# install_S1674_LOGIN_WALK_CALIBRATE.sh -- S1674 (the parent, S792, 26-Dec-2026; START_HERE_792 item 3b).
#   The login walk calibrated from its first run (17:11, 37 findings read one by one):
#   /root/portal/login_walk.py f371c865 -> TO_PINS (markup links only; a hand-over to another app opens; a script-drawn page is not
#   empty; a login's own home; owner-only answered only by that page; home_by_design; a write believed on a second open with a still
#   second; grants rules; a staff server error S1) . login_walk_config.json 05ff1764 -> calibrated true + home_by_design .
#   tile_grants.json 4cc5531e -> v60 (reception masks Meri attendance and Staff Register: both refused the shared login) .
#   login_walk_learned.json put aside (its 8 first-run guesses re-tested under the new rule).
#   [1/6] kit sums  [2/6] the ground  [3/6] walk_s1674 green, the live file red, a planted hole red  [4/6] backup, place, read back
#   [5/6] --probe (the owner's home once, the live shape)  [6/6] one calibrated walk now; its report.   Red after [4/6]: all put back.
#   No restart (the portal re-reads the grants file when it changes; the walk is cron 05:45).   DRY=1: [1]-[3].
#   --undo: bash /root/deploy/repo/deploy_kits/S1674_LOGIN_WALK_CALIBRATE/install_S1674_LOGIN_WALK_CALIBRATE.sh --undo
set -u
KIT="S1674_LOGIN_WALK_CALIBRATE"; KDIR="$(cd "$(dirname "$0")" && pwd)"
PD="${PD:-/root/portal}"; FIN="${FIN:-/root/finance}"; PY="${PY:-/root/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
NAMES="login_walk.py login_walk_config.json tile_grants.json"
from_of() { case "$1" in login_walk.py) echo f371c865;; login_walk_config.json) echo 05ff1764;; tile_grants.json) echo 4cc5531e;; esac; }
LRN="$PD/login_walk_learned.json"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1674_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0
pin() { awk -v n="$1" '$2==n{print $1}' "$KDIR/TO_PINS.md5"; }
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$3")/.$(basename "$3").s1674"; \cp "$1" "$t" && chmod --reference="$2" "$t" && chown --reference="$2" "$t" && mv -f "$t" "$3"; }
py() { (cd "$SCR" && env -u WALK_CONFIG -u WALK_LEARNED -u WALK_OUT TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout 900 "$PY" -W ignore -B "$@" 2>&1); }
put_back() { local ok=0 n f b
  for n in $NAMES; do f="$PD/$n"; b="$f.bak_S1674_$(from_of $n)"
    [ "$(m8 "$f")" = "$(from_of $n)" ] && continue
    if [ "$(m8 "$b")" = "$(from_of $n)" ] && swap_in "$b" "$b" "$f" && [ "$(m8 "$f")" = "$(from_of $n)" ]; then say "   $n back: $(from_of $n)"; else say "   !! $n NOT back: $(m8 "$f")"; ok=1; fi
  done
  if [ -f "$LRN.bak_S1674" ]; then \cp -p "$LRN.bak_S1674" "$LRN" && say "   the learned list back"; fi
  [ "$ok" = 0 ] && CHANGED=0; return $ok; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; say "   Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; fi
  release; rm -rf "${SCR:?}"; for n in $NAMES; do rm -f "$PD/.$n.s1674"; done; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
trap 'say "!! interrupted"; exit 1' INT TERM HUP
allgreen() { local r; r="$(echo "$1" | grep -E '^RESULT ' | tail -1)"; [ -n "$r" ] || return 1
  echo "$r" | awk '{split($3,a,"/"); exit !(a[1]==a[2] && a[2]>0)}'; }

if [ "${1:-}" = "--undo" ]; then
  n=0; for x in $NAMES; do [ "$(m8 "$PD/$x")" = "$(from_of $x)" ] || n=1; done
  [ "$n" = 0 ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  for x in $NAMES; do [ "$(m8 "$PD/$x")" = "$(from_of $x)" ] || [ "$(m8 "$PD/$x.bak_S1674_$(from_of $x)")" = "$(from_of $x)" ] || stop "!! --undo: the backup of $x is not $(from_of $x) - not undoing. Tell Claude."; done
  take_lock "--undo:" undo; CHANGED=1; put_back || { release; say "!! --undo incomplete - tell Claude"; exit 1; }
  FINISHED=1; release; say "$KIT: UNDONE (the three files back; the learned list back)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/6] KIT_ID.txt names another kit - nothing installed"
for n in $NAMES; do [ "$(m5 "to/$n")" = "$(pin $n)" ] || stop "!! [1/6] to/$n is not as built - nothing installed"; done
say "   [1/6] kit sums ok"
[ -x "$PY" ] || stop "!! [2/6] $PY is not there - STOP. Tell Claude."
done_n=0; for n in $NAMES; do [ "$(m5 "$PD/$n")" = "$(pin $n)" ] && done_n=$((done_n+1)); done
[ "$done_n" = 3 ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
for n in $NAMES; do [ "$(m8 "$PD/$n")" = "$(from_of $n)" ] || stop "!! [2/6] $PD/$n is $(m8 "$PD/$n"), not $(from_of $n) - it changed after this kit was built. Nothing changed. Tell Claude."; done
[ -f "$PD/clinic_sso.py" ] && [ -f "$FIN/doctor_core.py" ] || stop "!! [2/6] clinic_sso.py or doctor_core.py is not where the walk needs it - nothing changed. Tell Claude."
say "   [2/6] the ground: login_walk.py f371c865 . login_walk_config.json 05ff1764 . tile_grants.json 4cc5531e"
mkdir -p "$SCR/new" && \cp "$KDIR/to/login_walk.py" "$SCR/new/"
py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$SCR/new/login_walk.py" "$SCR/c.pyc" >/dev/null || stop "!! [3/6] the new file does not compile here - nothing installed"
py -c 'import json,sys; [json.load(open(a, encoding="utf-8")) for a in sys.argv[1:]]' "$KDIR/to/login_walk_config.json" "$KDIR/to/tile_grants.json" >/dev/null || stop "!! [3/6] a new JSON file does not read - nothing installed"
if [ -n "${WALK_CMD:-}" ]; then W="$($WALK_CMD new)"; WC="$($WALK_CMD old)"; WH="$($WALK_CMD hole)"; else
  W="$(py "$KDIR/walk_s1674.py" "$SCR/new/login_walk.py" "$PD/clinic_sso.py" "$FIN/doctor_core.py")"
  WC="$(py "$KDIR/walk_s1674.py" "$PD/login_walk.py" "$PD/clinic_sso.py" "$FIN/doctor_core.py")"
  WH="$(py "$KDIR/walk_s1674.py" "$SCR/new/login_walk.py" "$PD/clinic_sso.py" "$FIN/doctor_core.py" --hole)"; fi
allgreen "$W" || { echo "$W" | grep FAIL | head -5 | cut -c1-200; stop "!! [3/6] walk_s1674 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/6] the control (walk_s1674 on the live file) did not go red - nothing installed"
allgreen "$WH" && stop "!! [3/6] the planted gate hole did not go red - nothing installed"
say "   [3/6] $(echo "$W" | grep '^RESULT' | tail -1) on the new file; the live file red; a planted hole red"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }
take_lock "[4/6]" install
for n in $NAMES; do f="$PD/$n"; b="$f.bak_S1674_$(from_of $n)"
  \cp -p "$f" "$b" && chmod 600 "$b" && [ "$(m8 "$b")" = "$(from_of $n)" ] || stop "!! [4/6] the backup of $n did not read back - nothing placed"; done
[ -f "$LRN" ] && { \cp -p "$LRN" "$LRN.bak_S1674" || stop "!! [4/6] the learned list's backup failed - nothing placed"; }
CHANGED=1
for n in $NAMES; do swap_in "$KDIR/to/$n" "$PD/$n" "$PD/$n" && [ "$(m5 "$PD/$n")" = "$(pin $n)" ] || restore "[4/6] $n did not read back"; done
py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$PD/login_walk.py" "$SCR/c.pyc" >/dev/null || restore "[4/6] login_walk.py does not compile in place"
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
say "   [4/6] placed and read back: login_walk.py $(m8 "$PD/login_walk.py") . config $(m8 "$PD/login_walk_config.json") . tile_grants.json $(m8 "$PD/tile_grants.json") (backups .bak_S1674_*)"
if [ -n "${WALK_CMD:-}" ]; then PR="PROBE ok 200 /portal (rehearsal)"; else PR="$(cd "$PD" && py "$PD/login_walk.py" --probe)"; fi
echo "$PR" | grep -q '^PROBE ok 200' || restore "[5/6] the probe: $(echo "$PR" | tail -1 | cut -c1-160)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/6] forced red (rehearsal)"
say "   [5/6] $(echo "$PR" | tail -1 | cut -c1-200)"
[ -f "$LRN" ] && mv -f "$LRN" "$SCR/learned.old"
if [ -n "${WALK_CMD:-}" ]; then RN="login walk (rehearsal): 16 logins"; else RN="$(cd "$PD" && py "$PD/login_walk.py" --run)"; fi
if echo "$RN" | grep -q "BLIND\|Traceback" || ! echo "$RN" | grep -q "login walk"; then restore "[6/6] the walk: $(echo "$RN" | tail -1 | cut -c1-200)"; fi
[ "${FORCE_RED_AT:-}" = "6" ] && restore "[6/6] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [6/6] $(echo "$RN" | tail -1 | cut -c1-400)"
say "$KIT: INSTALLED (calibrated; the card's 'logins' row now speaks in S1/S2). Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
