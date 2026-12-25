#!/bin/bash
# install_S1624_JOB_PULSE.sh -- S1624 (the parent, S776, 25-Dec-2026; the doctor plan's D8a + D7b items 2 and 4; his "build max clubbed
#   together" 19:36). Every clinic cron line gets ONE appended piece at its end -- ' ; /root/finance/pulse_mark.sh <key> $?' -- so each job
#   leaves a run mark (its end time and exit code) in /root/finance/pulse/. The doctor's new check 'jobs' reads them every 15 minutes: a job
#   that missed its slot or ended with an error is on the Doctor card (S1 for a backup or the money road, else S2); a missed backup /
#   nightly reader, a failed backup and a missed day report are run once more by themselves (allow-list 2 and 4), only after one clean
#   night of marks. The jobs themselves are not changed; taking the piece away gives every line back byte for byte.
#   NEW /root/finance/job_marks.py . NEW /root/finance/pulse_mark.sh . /root/finance/doctor_core.py 65a6d0a1 (S1623) -> 'jobs' . crontab.
#   Off: /root/finance/_off/S1624_PULSE_OFF (no marks) . /root/finance/_off/S1624_RERUN_OFF (no re-runs).
#   [1/6] kit sums  [2/6] the ground  [3/6] walk_s1624 green on the TO with today's crontab, RED on the live files; the marks made on a copy
#   of today's crontab: every line parses, taken away = today's crontab  [4/6] backup, place, read back, compile
#   [5/6] the marked crontab in, read back; clinic-finance restarted, health, the log, the doors  [6/6] one mark written, the doctor's run.
#   Any red after [4/6]: everything put back (the crontab by taking the marks away; its backup if that fails).
#   DRY=1: [1]-[3].  --undo: bash /root/deploy/repo/deploy_kits/S1624_JOB_PULSE/install_S1624_JOB_PULSE.sh --undo
set -u
KIT="S1624_JOB_PULSE"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"
SPY="${SPY:-$ROOT/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
CRONTAB="${CRONTAB:-crontab}"; FPORT="${FPORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; DB="${DB:-$FD/finance.db}"
C="$FD/doctor_core.py"; CFROM=65a6d0a1; JM="$FD/job_marks.py"; MS="$FD/pulse_mark.sh"; PD="$FD/pulse"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1624_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; CRON_IN=0; FINISHED=0; T0="$(date +%s)"
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
CTO="$(pin doctor_core.py)"; JTO="$(pin job_marks.py)"; MTO="$(pin pulse_mark.sh)"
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
swap_in() { local t="$(dirname "$3")/.$(basename "$3").s1624"; \cp "$1" "$t" && chmod --reference="$2" "$t" && chown --reference="$2" "$t" && mv -f "$t" "$3"; }
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-900}" "$SPY" -W ignore -B "$@" 2>&1); }
jm() { (cd "$SCR" && PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata "$SPY" -B "$KDIR/to/job_marks.py" "$@"); }
nmarks() { grep -c ' ; /root/finance/pulse_mark.sh [A-Za-z0-9._-]* \$?' "$1" 2>/dev/null || true; }
# the crontab: marks taken away from what is there NOW (keeps any line another kit added since); the backup only if that fails
cron_back() { "$CRONTAB" -l > "$SCR/c_now.txt" 2>/dev/null || { say "   !! the crontab could not be read"; return 1; }
  [ "$(nmarks "$SCR/c_now.txt")" = 0 ] && { say "   crontab: no marks in it"; return 0; }
  jm --unmark "$SCR/c_now.txt" > "$SCR/c_back.txt" && [ "$(nmarks "$SCR/c_back.txt")" = 0 ] && "$CRONTAB" "$SCR/c_back.txt" && "$CRONTAB" -l > "$SCR/c_rb.txt" &&
    cmp -s "$SCR/c_back.txt" "$SCR/c_rb.txt" && { say "   crontab back: marks taken away ($(grep -c . "$SCR/c_back.txt") lines)"; return 0; }
  local b; b="$(ls -1t "$PD"/crontab.bak_S1624_* 2>/dev/null | head -1)"
  [ -n "$b" ] && "$CRONTAB" "$b" && say "   crontab back from its backup $(basename "$b")" && return 0
  say "   !! the crontab is NOT back - tell Claude"; return 1; }
files_back() { local ok=0
  if [ "$(m8 "$C")" != "$CFROM" ]; then
    if [ "$(m8 "$C.bak_S1624_$CFROM")" = "$CFROM" ] && swap_in "$C.bak_S1624_$CFROM" "$C.bak_S1624_$CFROM" "$C" && [ "$(m8 "$C")" = "$CFROM" ]; then
      say "   doctor_core.py back: $CFROM"; else say "   !! doctor_core.py NOT back: $(m8 "$C")"; ok=1; fi; fi
  rm -f "$JM" "$MS" "$PD/.since"; return $ok; }
put_back() { local ok=0; if [ "$CRON_IN" = 1 ]; then cron_back || ok=1; fi; [ "$ok" = 0 ] && CRON_IN=0
  files_back || ok=1; [ "$ok" = 0 ] && CHANGED=0; return $ok; }
restarts() { "$SYSTEMCTL" restart "$FSVC" || true; }
healths() { echo "finance $(wait200 "$FPORT" /finance/healthz)"; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restarts; say "   restarted: $(healths). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && { [ "$CHANGED" = 1 ] || [ "$CRON_IN" = 1 ]; }; then say "!! the run ended before its proof - putting back"; put_back; restarts; fi
  release; rm -rf "${SCR:?}"; rm -f "$FD/.doctor_core.py.s1624" "$FD/.job_marks.py.s1624" "$FD/.pulse_mark.sh.s1624"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
allgreen() { echo "$1" | grep -E '^RESULT ' | tail -1 | awk '{split($3,a,"/"); exit !(a[1]==a[2] && a[2]>0)}'; }
layf() { mkdir -p "$1"; \cp -p "$FD"/*.py "$1/" 2>/dev/null; \cp -p "$FD"/*.sh "$1/" 2>/dev/null
  find "$1" -maxdepth 1 \( -iname '*config*' -o -iname '*secret*' -o -iname '*keys*' -o -name '*.db*' \) -type f -delete; }
is_in() { [ "$(m5 "$C")" = "$CTO" ] && [ "$(m5 "$JM")" = "$JTO" ] && [ "$(m5 "$MS")" = "$MTO" ] && [ "$(nmarks "$SCR/c0.txt")" -gt 0 ]; }

if [ "${1:-}" = "--undo" ]; then
  "$CRONTAB" -l > "$SCR/c0.txt" 2>/dev/null || stop "!! --undo: the crontab could not be read - not undoing. Tell Claude."
  if [ "$(m8 "$C")" = "$CFROM" ] && [ ! -e "$JM" ] && [ "$(nmarks "$SCR/c0.txt")" = 0 ]; then say "-- $KIT is not installed; nothing to undo"; exit 0; fi
  h="$(m5 "$C")"; [ "$h" = "$CTO" ] || [ "${h:0:8}" = "$CFROM" ] || stop "!! --undo: doctor_core.py is ${h:0:8}, neither S1624's nor the one before it - not undoing. Tell Claude."
  [ "${h:0:8}" = "$CFROM" ] || [ "$(m8 "$C.bak_S1624_$CFROM")" = "$CFROM" ] || stop "!! --undo: the backup of doctor_core.py is not $CFROM - not undoing. Tell Claude."
  take_lock "--undo:" undo; CHANGED=1; CRON_IN=1; T0="$(date +%s)"
  put_back || { restarts; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  restarts; HH="$(healths)"; FINISHED=1; release
  echo "$HH" | grep -qE "finance [^2]" && { say "!! --undo: put back but $HH - tell Claude"; exit 1; }
  say "$KIT: UNDONE (the crontab's marks taken away . doctor_core.py $CFROM back . job_marks.py, pulse_mark.sh removed; $HH). The marks already written stay in $PD (read by nothing)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/6] KIT_ID.txt names another kit - nothing installed"
for f in doctor_core.py job_marks.py pulse_mark.sh; do [ -n "$(pin $f)" ] && [ "$(m5 "$KDIR/to/$f")" = "$(pin $f)" ] || stop "!! [1/6] to/$f is not as built - nothing installed"; done
say "   [1/6] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/6] $SPY is not there - STOP. Tell Claude."
"$SPY" -c 'import flask' >/dev/null 2>&1 || stop "!! [2/6] $SPY does not answer with flask - nothing changed. Tell Claude."
Z="${ZONE:-$(date +%z)}"; [ "$Z" = "+0530" ] || stop "!! [2/6] the server's clock is not IST ($Z) - the slots would be read wrong. Nothing changed. Tell Claude."
"$CRONTAB" -l > "$SCR/c0.txt" 2>/dev/null || stop "!! [2/6] the crontab could not be read - nothing changed. Tell Claude."
is_in && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
[ "$(nmarks "$SCR/c0.txt")" = 0 ] || stop "!! [2/6] the crontab already carries $(nmarks "$SCR/c0.txt") marks but the files are not this kit's - nothing changed. Tell Claude."
[ "$(m8 "$C")" = "$CFROM" ] || stop "!! [2/6] $C is $(m8 "$C"), not $CFROM - it changed after this kit was built. Nothing changed. Tell Claude."
[ -e "$JM" ] && stop "!! [2/6] $JM is already there ($(m8 "$JM")) - nothing changed. Tell Claude."
[ -e "$MS" ] && stop "!! [2/6] $MS is already there ($(m8 "$MS")) - nothing changed. Tell Claude."
say "   [2/6] the ground: doctor_core.py $CFROM . the clock IST . crontab $(grep -c . "$SCR/c0.txt") lines, no marks"
py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True); py_compile.compile(sys.argv[3], cfile=sys.argv[2], doraise=True)' \
  "$KDIR/to/doctor_core.py" "$SCR/c.pyc" "$KDIR/to/job_marks.py" >/dev/null || stop "!! [3/6] the files do not compile here - nothing installed"
sh -n "$KDIR/to/pulse_mark.sh" || stop "!! [3/6] pulse_mark.sh does not parse in sh - nothing installed"
[ -s "$DB" ] || stop "!! [3/6] $DB is not there - STOP. Tell Claude."
layf "$SCR/fnew"; layf "$SCR/fref"; \cp "$KDIR"/to/* "$SCR/fnew/"
if [ -n "${WALK_CMD:-}" ]; then W="$($WALK_CMD f new)"; WC="$($WALK_CMD f old)"; else
  W="$(py "$KDIR/walk_s1624.py" "$SCR/fnew" "$SCR/c0.txt")"; WC="$(py "$KDIR/walk_s1624.py" "$SCR/fref" "$SCR/c0.txt")"; fi
allgreen "$W" || { echo "$W" | grep -E "FAIL" | head -6 | cut -c1-200; stop "!! [3/6] walk_s1624 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/6] the control (walk_s1624 on the live files) did not go red - nothing installed"
jm --mark "$SCR/c0.txt" > "$SCR/c1.txt" 2> "$SCR/mark_report.txt" || stop "!! [3/6] the marks could not be made - nothing installed"
jm --unmark "$SCR/c1.txt" > "$SCR/c2.txt" && cmp -s "$SCR/c0.txt" "$SCR/c2.txt" || stop "!! [3/6] taking the marks away does not give today's crontab back - nothing installed"
SY="$(jm --syntax "$SCR/c1.txt")" || { echo "$SY" | head -4; stop "!! [3/6] a marked line does not parse in sh - nothing installed. Send a photo to Claude."; }
NM="$(nmarks "$SCR/c1.txt")"; LEFT="$(grep -c '^LEFT' "$SCR/mark_report.txt" || true)"
[ "$NM" -ge "${MIN_MARKS:-100}" ] || stop "!! [3/6] only $NM lines would be marked (expected 100 or more) - nothing installed. Tell Claude."
say "   [3/6] $(echo "$W" | grep '^RESULT' | tail -1) on the new files with today's crontab; control red; $NM lines marked, $LEFT left; taken away = today's; sh parses all"
grep '^LEFT' "$SCR/mark_report.txt" | head -5 | sed 's/^/        /'
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/6]" install
mkdir -p "$PD" && chmod 700 "$PD" || stop "!! [4/6] $PD could not be made - nothing placed"
TS="$(TZ=Asia/Kolkata date +%Y%m%d_%H%M%S)"
\cp "$SCR/c0.txt" "$PD/crontab.bak_S1624_$TS" && chmod 600 "$PD/crontab.bak_S1624_$TS" && cmp -s "$SCR/c0.txt" "$PD/crontab.bak_S1624_$TS" ||
  stop "!! [4/6] the crontab's backup did not read back - nothing placed"
\cp -p "$C" "$C.bak_S1624_$CFROM" && chmod 600 "$C.bak_S1624_$CFROM" && [ "$(m8 "$C.bak_S1624_$CFROM")" = "$CFROM" ] || stop "!! [4/6] the backup of doctor_core.py did not read back - nothing placed"
CHANGED=1
\cp "$KDIR/to/job_marks.py" "$FD/.job_marks.py.s1624" && chmod --reference="$C" "$FD/.job_marks.py.s1624" && chown --reference="$C" "$FD/.job_marks.py.s1624" &&
  mv -f "$FD/.job_marks.py.s1624" "$JM" && [ "$(m5 "$JM")" = "$JTO" ] || restore "[4/6] job_marks.py did not read back"
\cp "$KDIR/to/pulse_mark.sh" "$FD/.pulse_mark.sh.s1624" && chmod 755 "$FD/.pulse_mark.sh.s1624" && mv -f "$FD/.pulse_mark.sh.s1624" "$MS" &&
  [ "$(m5 "$MS")" = "$MTO" ] && [ -x "$MS" ] || restore "[4/6] pulse_mark.sh did not read back"
swap_in "$KDIR/to/doctor_core.py" "$C" "$C" && [ "$(m5 "$C")" = "$CTO" ] || restore "[4/6] doctor_core.py did not read back"
for f in "$C" "$JM"; do py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$f" "$SCR/c.pyc" >/dev/null || restore "[4/6] $(basename "$f") does not compile in place"; done
date +%s > "$PD/.since" || restore "[4/6] $PD/.since could not be written"
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
say "   [4/6] placed and read back: doctor_core.py $(m8 "$C") . job_marks.py $(m8 "$JM") . pulse_mark.sh $(m8 "$MS") (backups .bak_S1624_*, crontab.bak_S1624_$TS)"
"$CRONTAB" -l > "$SCR/c3.txt" 2>/dev/null && cmp -s "$SCR/c0.txt" "$SCR/c3.txt" || restore "[5/6] the crontab changed while this kit ran (another kit?)"
CRON_IN=1
"$CRONTAB" "$SCR/c1.txt" || restore "[5/6] the marked crontab was not taken"
"$CRONTAB" -l > "$SCR/c4.txt" 2>/dev/null && cmp -s "$SCR/c1.txt" "$SCR/c4.txt" || restore "[5/6] the crontab does not read back as marked"
[ "${FORCE_KILL_AT:-}" = "5" ] && kill -TERM $$
T0="$(date +%s)"; restarts; HH="$(healths)"
echo "$HH" | grep -qE "finance [^2]" && restore "[5/6] after the restart: $HH"
sleep "${NAP:-3}"
slog | grep -q "doctor_core mounted S1621" || restore "[5/6] the log does not say that doctor_core.py is mounted"
bad=$(slog | grep -iE "Traceback|NOT mounted|NOT loaded" | head -3)
[ -z "$bad" ] || restore "[5/6] the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
for d in /finance/console /finance/console/api/doctor /finance/console/doctor.js /finance/console/api/plan /finance/packs/errors; do
  c="$(hz "$FPORT" "$d")"; case "$c" in 404|5??|000) restore "[5/6] the door $d answers $c";; esac; done
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/6] forced red (rehearsal)"
FINISHED=1; CHANGED=0; CRON_IN=0; release
say "   [5/6] the crontab marked ($NM lines) and read back; restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): $HH . the log clean . the doors answer"
PULSE_DIR="$PD" sh "$MS" S1624_install 0; MK="$(cat "$PD/S1624_install" 2>/dev/null | awk '{print "exit "$2}')"
N1="$(cd "$FD" && PULSE_CRONTAB="$CRONTAB -l" TZ=Asia/Kolkata "$SPY" -B doctor_core.py --run 2>&1 | tail -2 | tr '\n' ' ')"
say "   [6/6] a test mark: ${MK:-NOT WRITTEN} . the doctor's run: ${N1:0:400}"
say "   Re-runs (allow-list 2 and 4) begin by themselves after one clean night of marks. ON: https://followup.dr-manoj.in/finance/console#s-doctor"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
