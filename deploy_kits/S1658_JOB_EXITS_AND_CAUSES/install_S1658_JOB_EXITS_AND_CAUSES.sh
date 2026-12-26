#!/bin/bash
# install_S1658_JOB_EXITS_AND_CAUSES.sh -- S1658 (the parent, S788, 26-Dec-2026). Two small doctor corrections, no restart:
#   (a) /root/finance/pulse/rules.json: bank_match.py and bank_match.py.2 end with exit 3 when the bank statement or the sale report has
#       not come yet ('waiting' -- they try again every 15 minutes till noon; the noon --final never exits 3). Without this, from 28-Dec
#       (the 48 h calibration over) that daily wait reads S1 and rings his phone. The file's other keys are kept.
#   (b) /root/finance/job_marks.py 448c7758 -> TO_PINS: push_patient_mirror.py's failure quoted from its own 'STOP:' line only (and a path
#       on the next line) -- never any other line of a job that handles patients.
#   [1/5] kit sums  [2/5] the ground  [3/5] walk_s1658 green on the new file + the rules, red on the live one; S1639's jobs walk 9/9 on it
#   [4/5] backup, place, the rules, read back  [5/5] the doctor's next run (every 15 min) reads both.  DRY=1: [1]-[3].
#   --undo: bash /root/deploy/repo/deploy_kits/S1658_JOB_EXITS_AND_CAUSES/install_S1658_JOB_EXITS_AND_CAUSES.sh --undo
set -u
KIT="S1658_JOB_EXITS_AND_CAUSES"; KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; PY="${PY:-/root/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
K39="${K39:-/root/deploy/repo/deploy_kits/S1639_MIRROR_AND_SHEETS}"
F="$FIN/job_marks.py"; PULSE="$FIN/pulse"; FROM=448c7758
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1658_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0
TO="$(awk '$2=="job_marks.py"{print $1}' "$KDIR/TO_PINS.md5")"
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$3")/.$(basename "$3").s1658"; \cp "$1" "$t" && chmod --reference="$2" "$t" && chown --reference="$2" "$t" && mv -f "$t" "$3"; }
put_back() { local r=0
  if [ "$(m8 "$F")" != "$FROM" ]; then
    if [ "$(m8 "$F.bak_S1658_$FROM")" = "$FROM" ] && swap_in "$F.bak_S1658_$FROM" "$F.bak_S1658_$FROM" "$F" && [ "$(m8 "$F")" = "$FROM" ]; then
      say "   job_marks.py back: $FROM"; else say "   !! job_marks.py NOT back: $(m8 "$F")"; r=1; fi; fi
  "$PY" -B "$KDIR/rules_s1658.py" "$PULSE" --undo | sed 's/^/   /'
  [ "$r" = 0 ] && CHANGED=0; return $r; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; say "   Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; fi
  release; rm -rf "${SCR:?}"; rm -f "$FIN/.job_marks.py.s1658"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
trap 'say "!! interrupted"; exit 1' INT TERM HUP
allgreen() { local r; r="$(echo "$1" | grep -E '^RESULT ' | tail -1)"; [ -n "$r" ] || return 1      # no RESULT line is never green (F-2459)
  echo "$r" | awk '{split($3,a,"/"); exit !(a[1]==a[2] && a[2]>0)}'; }
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-300}" nice -n 10 "$PY" -W ignore -B "$@" 2>&1); }

if [ "${1:-}" = "--undo" ]; then
  [ "$(m8 "$F")" = "$FROM" ] && ! "$PY" -B "$KDIR/rules_s1658.py" "$PULSE" --check >/dev/null 2>&1 && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  take_lock "--undo:" undo; CHANGED=1
  put_back || { release; say "!! --undo incomplete - tell Claude"; exit 1; }
  FINISHED=1; release; say "$KIT: UNDONE (job_marks.py $FROM back; bank_match's exit 3 is a finding again)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing installed"
[ -n "$TO" ] && [ "$(m5 "$KDIR/to/job_marks.py")" = "$TO" ] || stop "!! [1/5] to/job_marks.py is not as built - nothing installed"
say "   [1/5] kit sums ok"
[ -x "$PY" ] || stop "!! [2/5] $PY is not there - STOP. Tell Claude."
[ -d "$PULSE" ] || stop "!! [2/5] $PULSE is not there - STOP. Nothing changed. Tell Claude."
if [ "$(m5 "$F")" = "$TO" ] && "$PY" -B "$KDIR/rules_s1658.py" "$PULSE" --check >/dev/null 2>&1; then say "$KIT: ALREADY in place - nothing to do"; exit 0; fi
[ "$(m8 "$F")" = "$FROM" ] || stop "!! [2/5] $F is $(m8 "$F"), not $FROM - it changed after this kit was built. Nothing changed. Tell Claude."
if [ -f "$PULSE/rules.json" ]; then "$PY" -c 'import json,sys; x=json.load(open(sys.argv[1])); assert isinstance(x, dict)' "$PULSE/rules.json" 2>/dev/null \
  || stop "!! [2/5] $PULSE/rules.json is not a readable JSON object - nothing changed. Tell Claude."; RJ="present"; else RJ="absent (made by this kit)"; fi
say "   [2/5] the ground: job_marks.py $FROM . rules.json $RJ"
py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$KDIR/to/job_marks.py" "$SCR/c.pyc" >/dev/null || stop "!! [3/5] to/job_marks.py does not compile here - nothing installed"
mkdir -p "$SCR/new" "$SCR/old" "$SCR/r"; \cp "$KDIR/to/job_marks.py" "$SCR/new/"; \cp -p "$F" "$SCR/old/"
[ -f "$PULSE/rules.json" ] && \cp "$PULSE/rules.json" "$SCR/r/rules.json"; "$PY" -B "$KDIR/rules_s1658.py" "$SCR/r" >/dev/null || stop "!! [3/5] the rules step failed on a copy - nothing installed"
echo '{}' > "$SCR/r0.json"
W="$(py "$KDIR/walk_s1658.py" "$SCR/new" "$SCR/r/rules.json")"; WC="$(py "$KDIR/walk_s1658.py" "$SCR/old" "$SCR/r0.json")"
allgreen "$W" || { echo "$W" | grep -E "FAIL" | head -4 | cut -c1-200; stop "!! [3/5] walk_s1658 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/5] the control (the live file, no rule) did not go red - nothing installed"
J39="(S1639's jobs walk not found)"
if [ -f "$K39/walk_s1639_jobs.py" ]; then J="$(py "$K39/walk_s1639_jobs.py" "$SCR/new")"; echo "$J" | grep -q "^WALK jobs \([0-9]*\)/\1$" || stop "!! [3/5] S1639's jobs walk is not green on the new file - nothing installed"; J39="$(echo "$J" | grep '^WALK' | tail -1)"; fi
say "   [3/5] $(echo "$W" | grep '^RESULT' | tail -1); control $(echo "$WC" | grep '^RESULT' | tail -1 | awk '{print $3}') (red); $J39"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/5]" install
\cp -p "$F" "$F.bak_S1658_$FROM" && chmod 600 "$F.bak_S1658_$FROM" && [ "$(m8 "$F.bak_S1658_$FROM")" = "$FROM" ] || stop "!! [4/5] the backup of job_marks.py did not read back - nothing placed"
[ -f "$PULSE/rules.json" ] && { \cp -p "$PULSE/rules.json" "$PULSE/rules.json.bak_S1658"; chmod 600 "$PULSE/rules.json.bak_S1658"; }
CHANGED=1
swap_in "$KDIR/to/job_marks.py" "$F" "$F" && [ "$(m5 "$F")" = "$TO" ] || restore "[4/5] job_marks.py did not read back"
py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$F" "$SCR/c.pyc" >/dev/null || restore "[4/5] job_marks.py does not compile in place"
RS="$("$PY" -B "$KDIR/rules_s1658.py" "$PULSE" 2>&1)" || restore "[4/5] the rules step failed: $RS"
"$PY" -B "$KDIR/rules_s1658.py" "$PULSE" --check >/dev/null || restore "[4/5] the rules did not read back"
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [4/5] placed and read back: job_marks.py $(m8 "$F") (backup .bak_S1658_$FROM); $RS"
say "   [5/5] the doctor's next run (within 15 min) reads both: bank_match's 'waiting' leaves the card; push_patient_mirror.py says its STOP line after its next run (08:00)"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
