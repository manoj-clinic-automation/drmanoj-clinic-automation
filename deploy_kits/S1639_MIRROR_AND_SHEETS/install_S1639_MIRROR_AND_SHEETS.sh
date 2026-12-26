#!/bin/bash
# install_S1639_MIRROR_AND_SHEETS.sh -- S1639 (the parent, S781, 26-Dec-2026; his "Proceed" 07:00). Two files and one repair:
#   /root/finance/job_marks.py         821cffd1 (S1638) -> TO_PINS  a failed job's cause names what was held (the tab and its counts) first
#   /root/state_backup/sheets_pull.py  09b08eae -> TO_PINS          'run --accept <book>' takes one book's new size once, the old kept
#   the health mirror (his own record's nightly copy to Drive): rclone found or put back (apt), linked where cron looks, the sign-in
#   checked without printing it, the 02:30 line started once in the background (mirror_s1639.sh). No health-systems file is changed.
#   No crontab change, no table, no door.
#   [1/6] kit sums  [2/6] the ground  [3/6] walk_s1639 green on the TO, RED on the live files; S1624's walk no worse
#   [4/6] backups, place, read back, compile  [5/6] clinic-finance restarted, health, the log, the doors  [6/6] the mirror + the doctor.
#   Any red after [4/6]: both files put back (the mirror step never makes the kit red).   DRY=1: [1]-[3].
#   --undo: bash /root/deploy/repo/deploy_kits/S1639_MIRROR_AND_SHEETS/install_S1639_MIRROR_AND_SHEETS.sh --undo
set -u
KIT="S1639_MIRROR_AND_SHEETS"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; SB="${SB:-$ROOT/state_backup}"
SPY="${SPY:-$ROOT/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
FPORT="${FPORT:-8106}"; FSVC="${FSVC:-clinic-finance}"
NAMES="job_marks.py sheets_pull.py"
path_of() { case "$1" in sheets_pull.py) echo "$SB/$1";; *) echo "$FD/$1";; esac; }
from_of() { case "$1" in job_marks.py) echo 821cffd1;; sheets_pull.py) echo 09b08eae;; esac; }
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1639_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$3")/.$(basename "$3").s1639"; \cp "$1" "$t" && chmod --reference="$2" "$t" && chown --reference="$2" "$t" && mv -f "$t" "$3"; }
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-1200}" "$SPY" -W ignore -B "$@" 2>&1); }
put_back() { local ok=0 n f fr
  for n in $NAMES; do f="$(path_of "$n")"; fr="$(from_of "$n")"
    [ "$(m8 "$f")" = "$fr" ] && continue
    if [ "$(m8 "$f.bak_S1639_$fr")" = "$fr" ] && swap_in "$f.bak_S1639_$fr" "$f.bak_S1639_$fr" "$f" && [ "$(m8 "$f")" = "$fr" ]; then say "   $n back: $fr"
    else say "   !! $n NOT back: $(m8 "$f")"; ok=1; fi; done
  [ "$ok" = 0 ] && CHANGED=0; return $ok; }
restarts() { "$SYSTEMCTL" restart "$FSVC" || true; }
healths() { echo "finance $(wait200 "$FPORT" /finance/healthz)"; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restarts; say "   restarted: $(healths). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restarts; fi
  release; rm -rf "${SCR:?}"; for n in $NAMES; do f="$(path_of "$n")"; rm -f "$(dirname "$f")/.$n.s1639"; done
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
allgreen() { echo "$1" | grep -E '^RESULT ' | tail -1 | awk '{split($3,a,"/"); exit !(a[1]==a[2] && a[2]>0)}'; }
passed() { echo "$1" | grep -E '^RESULT ' | tail -1 | awk '{split($3,a,"/"); print a[1]+0}'; }

if [ "${1:-}" = "--undo" ]; then
  done_any=0; for n in $NAMES; do [ "$(m8 "$(path_of "$n")")" = "$(from_of "$n")" ] || done_any=1; done
  [ "$done_any" = 0 ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  for n in $NAMES; do f="$(path_of "$n")"; fr="$(from_of "$n")"
    [ "$(m8 "$f")" = "$fr" ] || [ "$(m8 "$f.bak_S1639_$fr")" = "$fr" ] || stop "!! --undo: the backup of $n is not $fr - not undoing. Tell Claude."; done
  take_lock "--undo:" undo; CHANGED=1; T0="$(date +%s)"
  put_back || { restarts; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  restarts; HH="$(healths)"; FINISHED=1; release
  echo "$HH" | grep -qE "finance [^2]" && { say "!! --undo: put back but $HH - tell Claude"; exit 1; }
  bash "$KDIR/mirror_s1639.sh" --undo; say "$KIT: UNDONE (job_marks.py 821cffd1 . sheets_pull.py 09b08eae back; $HH)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/6] KIT_ID.txt names another kit - nothing installed"
for n in $NAMES; do [ -n "$(pin "$n")" ] && [ "$(m5 "$KDIR/to/$n")" = "$(pin "$n")" ] || stop "!! [1/6] to/$n is not as built - nothing installed"; done
say "   [1/6] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/6] $SPY is not there - STOP. Tell Claude."
all_in=1; for n in $NAMES; do [ "$(m5 "$(path_of "$n")")" = "$(pin "$n")" ] || all_in=0; done
[ "$all_in" = 1 ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
for n in $NAMES; do f="$(path_of "$n")"
  [ "$(m8 "$f")" = "$(from_of "$n")" ] || stop "!! [2/6] $f is $(m8 "$f"), not $(from_of "$n") - it changed after this kit was built. Nothing changed. Tell Claude."; done
say "   [2/6] the ground: job_marks.py 821cffd1 . sheets_pull.py 09b08eae"
for n in $NAMES; do py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$KDIR/to/$n" "$SCR/c.pyc" >/dev/null || stop "!! [3/6] to/$n does not compile here - nothing installed"; done
mkdir -p "$SCR/new" "$SCR/live" "$SCR/f24new" "$SCR/f24old"
for n in $NAMES; do \cp "$KDIR/to/$n" "$SCR/new/"; \cp -p "$(path_of "$n")" "$SCR/live/"; done
if [ -n "${WALK_CMD:-}" ]; then W="$($WALK_CMD new)"; WC="$($WALK_CMD old)"; R24="RESULT x 1/1"; R24o="$R24"; else
  K="$KDIR/.."; [ -d "$K/S1624_JOB_PULSE" ] || K="${KITS:-/root/deploy/repo/deploy_kits}"     # a copy run from /tmp finds the others in the repo
  [ -d "$K/S1624_JOB_PULSE" ] || stop "!! [3/6] the kit S1624_JOB_PULSE is not in $K - nothing installed. Tell Claude."
  W="$(py "$KDIR/walk_s1639.py" "$SCR/new" "$SCR/new")"
  WC="$(py "$KDIR/walk_s1639.py" "$SCR/live" "$SCR/live")"
  \cp -p "$FD/pulse_mark.sh" "$FD/doctor_core.py" "$SCR/f24new/"; \cp -p "$FD/pulse_mark.sh" "$FD/doctor_core.py" "$FD/job_marks.py" "$SCR/f24old/"; \cp "$KDIR/to/job_marks.py" "$SCR/f24new/"
  crontab -l > "$SCR/ct.txt" 2>/dev/null; chmod 600 "$SCR/ct.txt"
  R24="$(py "$K/S1624_JOB_PULSE/walk_s1624.py" "$SCR/f24new" "$SCR/ct.txt")"; R24o="$(py "$K/S1624_JOB_PULSE/walk_s1624.py" "$SCR/f24old" "$SCR/ct.txt")"; fi
allgreen "$W" || { echo "$W" | grep -E "FAIL" | head -6 | cut -c1-200; stop "!! [3/6] walk_s1639 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/6] the control (walk_s1639 on the live files) did not go red - nothing installed"
new="$(passed "$R24")"; old="$(passed "$R24o")"
[ "${new:-0}" -ge "${old:-0}" ] && [ "${old:-0}" -gt 0 ] || stop "!! [3/6] S1624's walk passes fewer checks on the new job_marks.py ($new) than on the live one ($old) - nothing installed"
say "   [3/6] $(echo "$W" | grep '^RESULT' | tail -1) on the new files; control $(echo "$WC" | grep '^RESULT' | tail -1 | awk '{print $3}') (red); S1624 $new (live $old)"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/6]" install
for n in $NAMES; do f="$(path_of "$n")"; fr="$(from_of "$n")"
  \cp -p "$f" "$f.bak_S1639_$fr" && chmod 600 "$f.bak_S1639_$fr" && [ "$(m8 "$f.bak_S1639_$fr")" = "$fr" ] || { [ "$CHANGED" = 1 ] && restore "[4/6] the backup of $n did not read back"; stop "!! [4/6] the backup of $n did not read back - nothing placed"; }; done
CHANGED=1
for n in $NAMES; do f="$(path_of "$n")"
  swap_in "$KDIR/to/$n" "$f" "$f" && [ "$(m5 "$f")" = "$(pin "$n")" ] || restore "[4/6] $n did not read back"
  py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$f" "$SCR/c.pyc" >/dev/null || restore "[4/6] $n does not compile in place"
  [ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$; done
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
say "   [4/6] placed and read back: job_marks.py $(m8 "$FD/job_marks.py") . sheets_pull.py $(m8 "$SB/sheets_pull.py") (backups .bak_S1639_*)"
T0="$(date +%s)"; restarts; HH="$(healths)"
echo "$HH" | grep -qE "finance [^2]" && restore "[5/6] after the restart: $HH"
sleep "${NAP:-3}"
bad=$(slog | grep -iE "Traceback|NOT mounted|NOT loaded" | head -3)
[ -z "$bad" ] || restore "[5/6] the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
for d in /finance/console /finance/console/api/doctor /finance/health; do
  c="$(hz "$FPORT" "$d")"; case "$c" in 404|5??|000) restore "[5/6] the door $d answers $c";; esac; done
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/6] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [5/6] restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): $HH . the log clean . the doors answer"
say "   [6/6] the health mirror:"
if [ -z "${WALK_CMD:-}" ] || [ -n "${MIRROR_ENV:-}" ]; then env ${MIRROR_ENV:-} bash "$KDIR/mirror_s1639.sh"; MR=$?; else MR=0; fi
[ "$MR" = 0 ] || say "   (the mirror step said why above; the kit itself is in)"
if [ -z "${WALK_CMD:-}" ]; then
  H1="$(cd "$SB" && "$SPY" -B sheets_pull.py list 2>&1 | tail -6 | sed -E 's/[0-9]{5,}/#/g')"
  say "   the sheets backup now:"; echo "$H1" | sed 's/^/     /'
  J1="$(cd "$FD" && TZ=Asia/Kolkata "$SPY" -B job_marks.py --list 2>&1 | grep '^FINDING' | cut -c1-260)"
  say "   the jobs' findings now:"; echo "${J1:-   (none)}" | sed 's/^/     /'
fi
say "   ON: https://followup.dr-manoj.in/finance/console#s-doctor"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
