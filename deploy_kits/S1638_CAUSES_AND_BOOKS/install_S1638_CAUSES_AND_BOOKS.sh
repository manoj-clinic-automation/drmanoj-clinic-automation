#!/bin/bash
# install_S1638_CAUSES_AND_BOOKS.sh -- S1638 (the parent, S781, 26-Dec-2026; his "clubbed together maximum" 06:15). Three files, one run:
#   /root/finance/slip_lookup.py      acd7b14d -> TO_PINS  the skipped-number check counts a number only by its own book's rows (AF-50)
#   /root/finance/job_marks.py        2127e2bf -> TO_PINS  a failed job's finding on the Doctor card carries its cause from its own log
#   /root/state_backup/code_bundle.py 6e583148 -> TO_PINS  a third small sibling on Drive: the money road's seven files (AF-51)
#   No crontab change, no table, no new door. The Drive slot code_money_road.tar.gz was made in the owner's folder on 26-Dec.
#   [1/6] kit sums  [2/6] the ground  [3/6] walk_s1638 green on the TO, RED on the live files; S1624's walk no worse
#   [4/6] backups, place, read back, compile  [5/6] clinic-finance restarted, health, the log, the doors  [6/6] the doctor's run + the books.
#   Any red after [4/6]: all three put back.   DRY=1: [1]-[3].
#   --undo: bash /root/deploy/repo/deploy_kits/S1638_CAUSES_AND_BOOKS/install_S1638_CAUSES_AND_BOOKS.sh --undo
set -u
KIT="S1638_CAUSES_AND_BOOKS"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; SB="${SB:-$ROOT/state_backup}"
SPY="${SPY:-$ROOT/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
FPORT="${FPORT:-8106}"; FSVC="${FSVC:-clinic-finance}"
NAMES="slip_lookup.py job_marks.py code_bundle.py"
path_of() { case "$1" in code_bundle.py) echo "$SB/$1";; *) echo "$FD/$1";; esac; }
from_of() { case "$1" in slip_lookup.py) echo acd7b14d;; job_marks.py) echo 2127e2bf;; code_bundle.py) echo 6e583148;; esac; }
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1638_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0; T0="$(date +%s)"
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
swap_in() { local t="$(dirname "$3")/.$(basename "$3").s1638"; \cp "$1" "$t" && chmod --reference="$2" "$t" && chown --reference="$2" "$t" && mv -f "$t" "$3"; }
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-1200}" "$SPY" -W ignore -B "$@" 2>&1); }
put_back() { local ok=0 n f fr
  for n in $NAMES; do f="$(path_of "$n")"; fr="$(from_of "$n")"
    [ "$(m8 "$f")" = "$fr" ] && continue
    if [ "$(m8 "$f.bak_S1638_$fr")" = "$fr" ] && swap_in "$f.bak_S1638_$fr" "$f.bak_S1638_$fr" "$f" && [ "$(m8 "$f")" = "$fr" ]; then say "   $n back: $fr"
    else say "   !! $n NOT back: $(m8 "$f")"; ok=1; fi; done
  [ "$ok" = 0 ] && CHANGED=0; return $ok; }
restarts() { "$SYSTEMCTL" restart "$FSVC" || true; }
healths() { echo "finance $(wait200 "$FPORT" /finance/healthz)"; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restarts; say "   restarted: $(healths). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; restarts; fi
  release; rm -rf "${SCR:?}"; for n in $NAMES; do f="$(path_of "$n")"; rm -f "$(dirname "$f")/.$n.s1638"; done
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
    [ "$(m8 "$f")" = "$fr" ] || [ "$(m8 "$f.bak_S1638_$fr")" = "$fr" ] || stop "!! --undo: the backup of $n is not $fr - not undoing. Tell Claude."; done
  take_lock "--undo:" undo; CHANGED=1; T0="$(date +%s)"
  put_back || { restarts; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  restarts; HH="$(healths)"; FINISHED=1; release
  echo "$HH" | grep -qE "finance [^2]" && { say "!! --undo: put back but $HH - tell Claude"; exit 1; }
  say "$KIT: UNDONE (slip_lookup.py acd7b14d . job_marks.py 2127e2bf . code_bundle.py 6e583148 back; $HH)."; exit 0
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
[ -f "$SB/code_nightly.tar.gz" ] || stop "!! [2/6] $SB/code_nightly.tar.gz is not there (the walk reads it) - nothing installed"
[ -f "$FD/finance.db" ] || stop "!! [2/6] $FD/finance.db is not there - nothing installed"
say "   [2/6] the ground: slip_lookup.py acd7b14d . job_marks.py 2127e2bf . code_bundle.py 6e583148"
for n in $NAMES; do py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$KDIR/to/$n" "$SCR/c.pyc" >/dev/null || stop "!! [3/6] to/$n does not compile here - nothing installed"; done
mkdir -p "$SCR/new" "$SCR/live" "$SCR/f24new" "$SCR/f24old"
for n in $NAMES; do \cp "$KDIR/to/$n" "$SCR/new/"; \cp -p "$(path_of "$n")" "$SCR/live/"; done
"$SPY" -c 'import sqlite3,sys; s=sqlite3.connect("file:%s?mode=ro" % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close()' "$FD/finance.db" "$SCR/db.copy" || stop "!! [3/6] could not copy finance.db for the walk - nothing installed"
chmod 600 "$SCR/db.copy"
if [ -n "${WALK_CMD:-}" ]; then W="$($WALK_CMD new)"; WC="$($WALK_CMD old)"; R24="RESULT x 1/1"; R24o="$R24"; else
  K="$KDIR/.."; [ -d "$K/S1624_JOB_PULSE" ] || K="${KITS:-/root/deploy/repo/deploy_kits}"     # a copy run from /tmp finds the others in the repo
  [ -d "$K/S1624_JOB_PULSE" ] || stop "!! [3/6] the kit S1624_JOB_PULSE is not in $K - nothing installed. Tell Claude."
  W="$(S1638_OLD_SLIPS="$SCR/live" py "$KDIR/walk_s1638.py" "$SCR/new" "$SCR/new" "$SCR/new" "$SCR/db.copy" "$SB/code_nightly.tar.gz")"
  WC="$(S1638_OLD_SLIPS="$SCR/live" py "$KDIR/walk_s1638.py" "$SCR/live" "$SCR/live" "$SCR/live" "$SCR/db.copy" "$SB/code_nightly.tar.gz")"
  \cp -p "$FD/pulse_mark.sh" "$FD/doctor_core.py" "$SCR/f24new/"; \cp -p "$FD/pulse_mark.sh" "$FD/doctor_core.py" "$FD/job_marks.py" "$SCR/f24old/"; \cp "$KDIR/to/job_marks.py" "$SCR/f24new/"
  crontab -l > "$SCR/ct.txt" 2>/dev/null; chmod 600 "$SCR/ct.txt"
  R24="$(py "$K/S1624_JOB_PULSE/walk_s1624.py" "$SCR/f24new" "$SCR/ct.txt")"; R24o="$(py "$K/S1624_JOB_PULSE/walk_s1624.py" "$SCR/f24old" "$SCR/ct.txt")"; fi
rm -f "$SCR/db.copy" "$SCR"/db.copy.walk*
allgreen "$W" || { echo "$W" | grep -E "FAIL" | head -6 | cut -c1-200; stop "!! [3/6] walk_s1638 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/6] the control (walk_s1638 on the live files) did not go red - nothing installed"
new="$(passed "$R24")"; old="$(passed "$R24o")"
[ "${new:-0}" -ge "${old:-0}" ] && [ "${old:-0}" -gt 0 ] || stop "!! [3/6] S1624's walk passes fewer checks on the new job_marks.py ($new) than on the live one ($old) - nothing installed"
say "   [3/6] $(echo "$W" | grep '^RESULT' | tail -1) on the new files; control $(echo "$WC" | grep '^RESULT' | tail -1 | awk '{print $3}') (red); S1624 $new (live $old)"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/6]" install
for n in $NAMES; do f="$(path_of "$n")"; fr="$(from_of "$n")"
  \cp -p "$f" "$f.bak_S1638_$fr" && chmod 600 "$f.bak_S1638_$fr" && [ "$(m8 "$f.bak_S1638_$fr")" = "$fr" ] || { [ "$CHANGED" = 1 ] && restore "[4/6] the backup of $n did not read back"; stop "!! [4/6] the backup of $n did not read back - nothing placed"; }; done
CHANGED=1
for n in $NAMES; do f="$(path_of "$n")"
  swap_in "$KDIR/to/$n" "$f" "$f" && [ "$(m5 "$f")" = "$(pin "$n")" ] || restore "[4/6] $n did not read back"
  py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$f" "$SCR/c.pyc" >/dev/null || restore "[4/6] $n does not compile in place"
  [ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$; done
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
say "   [4/6] placed and read back: slip_lookup.py $(m8 "$FD/slip_lookup.py") . job_marks.py $(m8 "$FD/job_marks.py") . code_bundle.py $(m8 "$SB/code_bundle.py") (backups .bak_S1638_*)"
T0="$(date +%s)"; restarts; HH="$(healths)"
echo "$HH" | grep -qE "finance [^2]" && restore "[5/6] after the restart: $HH"
sleep "${NAP:-3}"
bad=$(slog | grep -iE "Traceback|NOT mounted|NOT loaded" | head -3)
[ -z "$bad" ] || restore "[5/6] the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
for d in /finance/console /finance/console/api/doctor /finance/clinic/day /finance/health; do
  c="$(hz "$FPORT" "$d")"; case "$c" in 404|5??|000) restore "[5/6] the door $d answers $c";; esac; done
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/6] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [5/6] restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): $HH . the log clean . the doors answer"
if [ -z "${WALK_CMD:-}" ]; then
  N1="$(cd "$FD" && TZ=Asia/Kolkata "$SPY" -B doctor_core.py --run 2>&1 | tail -1)"
  say "   [6/6] the doctor's run: ${N1:0:300}"
  J1="$(cd "$FD" && TZ=Asia/Kolkata "$SPY" -B job_marks.py --list 2>&1 | grep '^FINDING' | cut -c1-260)"
  say "   the jobs' findings now:"; echo "${J1:-   (none)}" | sed 's/^/     /'
  B1="$(cd "$FD" && TZ=Asia/Kolkata "$SPY" -B -c 'import sqlite3,slip_lookup,datetime as d
c=sqlite3.connect("file:finance.db?mode=ro",uri=True); t=d.date.today()
for k in range(3):
    x=(t-d.timedelta(days=k)).isoformat(); print(x, [(b["label"],b["first"],b["last"],b["written"],len(b["skipped"])) for b in slip_lookup.book_check(c,x)])' 2>&1 | tail -3)"
  say "   the books (day: label, first, last, written, skipped):"; echo "$B1" | sed 's/^/     /'
fi
say "   ON: https://followup.dr-manoj.in/finance/console#s-doctor"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
