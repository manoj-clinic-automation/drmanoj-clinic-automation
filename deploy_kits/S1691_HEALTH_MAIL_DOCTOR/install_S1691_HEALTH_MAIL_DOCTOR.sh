#!/bin/bash
# install_S1691_HEALTH_MAIL_DOCTOR.sh -- S1691 (the parent, S804, 27-Dec-2026; his word 27-Dec 11:34: the doctor section of the
#   daily mail "needs improvement"). /root/wa/clinic_health_report.py 7af21432 -> TO_PINS: the 08:00 Clinic health mail opens with a
#   laid-out DOCTOR section (totals; NEEDS YOU, each with its action and its page on a line of its own; S1/S2 only watched; one line
#   per project) in place of doctor_core's one 300-character line, and the timer jobs' times read in IST, never UTC.
#   doctor_core.py is not touched (its line stays the card's). Read-only like before; the mail still sends once a day.
#   [1/5] kit sums  [2/5] the ground  [3/5] walk_s1691 green on the new file, red on the live one  [4/5] backup, place, read back,
#   compile  [5/5] the section rendered from the live finance.db opened read-only (no mail sent).
#   No restart (the 08:00 timer runs the file fresh). Red after [4/5]: put back.  DRY=1: [1]-[3].
#   --undo: bash /root/deploy/repo/deploy_kits/S1691_HEALTH_MAIL_DOCTOR/install_S1691_HEALTH_MAIL_DOCTOR.sh --undo
set -u
KIT="S1691_HEALTH_MAIL_DOCTOR"; KDIR="$(cd "$(dirname "$0")" && pwd)"
WA="${WA:-/root/wa}"; FIN="${FIN:-/root/finance}"; PY="${PY:-/root/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
G="$WA/clinic_health_report.py"; GFROM=7af21432; DB="${DB:-$FIN/finance.db}"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1691_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0
GTO="$(awk '$2=="to/clinic_health_report.py"{print $1}' "$KDIR/TO_PINS.md5")"
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$3")/.$(basename "$3").s1691"; \cp "$1" "$t" && chmod --reference="$2" "$t" && chown --reference="$2" "$t" && mv -f "$t" "$3"; }
py() { (cd "$SCR" && env TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout 300 "$PY" -W ignore -B "$@" 2>&1); }
put_back() { local ok=0
  if [ "$(m8 "$G")" != "$GFROM" ]; then
    if [ "$(m8 "$G.bak_S1691_$GFROM")" = "$GFROM" ] && swap_in "$G.bak_S1691_$GFROM" "$G.bak_S1691_$GFROM" "$G" && [ "$(m8 "$G")" = "$GFROM" ]; then say "   clinic_health_report.py back: $GFROM"; else say "   !! clinic_health_report.py NOT back: $(m8 "$G")"; ok=1; fi; fi
  [ "$ok" = 0 ] && CHANGED=0; return $ok; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; say "   Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; fi
  release; rm -rf "${SCR:?}"; rm -f "$WA/.clinic_health_report.py.s1691"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
trap 'say "!! interrupted"; exit 1' INT TERM HUP
allgreen() { local r; r="$(echo "$1" | grep -E '^RESULT ' | tail -1)"; [ -n "$r" ] || return 1
  echo "$r" | awk '{split($3,a,"/"); exit !(a[1]==a[2] && a[2]>0)}'; }

if [ "${1:-}" = "--undo" ]; then
  hg="$(m5 "$G")"
  [ "${hg:0:8}" = "$GFROM" ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }
  [ "$hg" = "$GTO" ] || stop "!! --undo: clinic_health_report.py is ${hg:0:8}, neither S1691's nor the one before it - not undoing. Tell Claude."
  [ "$(m8 "$G.bak_S1691_$GFROM")" = "$GFROM" ] || stop "!! --undo: the backup is not $GFROM - not undoing. Tell Claude."
  take_lock "--undo:" undo; CHANGED=1; put_back || { release; say "!! --undo incomplete - tell Claude"; exit 1; }
  FINISHED=1; release; say "$KIT: UNDONE (clinic_health_report.py back: $GFROM)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing installed"
[ -n "$GTO" ] && [ "$(m5 "$KDIR/to/clinic_health_report.py")" = "$GTO" ] || stop "!! [1/5] the kit's file is not as built - nothing installed"
say "   [1/5] kit sums ok"
[ -x "$PY" ] || stop "!! [2/5] $PY is not there - STOP. Tell Claude."
[ "$(m5 "$G")" = "$GTO" ] && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
[ "$(m8 "$G")" = "$GFROM" ] || stop "!! [2/5] $G is $(m8 "$G"), not $GFROM - it changed after this kit was built. Nothing changed. Tell Claude."
[ -f "$FIN/doctor_core.py" ] && [ -f "$DB" ] || stop "!! [2/5] doctor_core.py or finance.db is not where the mail reads it - nothing changed. Tell Claude."
say "   [2/5] the ground: clinic_health_report.py $GFROM"
py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$KDIR/to/clinic_health_report.py" "$SCR/c.pyc" >/dev/null || stop "!! [3/5] the new file does not compile here - nothing installed"
W="$(py "$KDIR/walk_s1691.py" "$KDIR/to/clinic_health_report.py" "$FIN")"
WC="$(py "$KDIR/walk_s1691.py" "$G" "$FIN")"
allgreen "$W" || { echo "$W" | grep FAIL | head -5 | cut -c1-200; stop "!! [3/5] walk_s1691 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/5] the control (walk_s1691 on the live file) did not go red - nothing installed"
say "   [3/5] $(echo "$W" | grep '^RESULT' | tail -1) on the new file, the live file red"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }
take_lock "[4/5]" install
\cp -p "$G" "$G.bak_S1691_$GFROM" && chmod 600 "$G.bak_S1691_$GFROM" && [ "$(m8 "$G.bak_S1691_$GFROM")" = "$GFROM" ] || stop "!! [4/5] the backup did not read back - nothing placed"
CHANGED=1
swap_in "$KDIR/to/clinic_health_report.py" "$G" "$G" && [ "$(m5 "$G")" = "$GTO" ] || restore "[4/5] clinic_health_report.py did not read back"
py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$G" "$SCR/c.pyc" >/dev/null || restore "[4/5] clinic_health_report.py does not compile in place"
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/5] forced red (rehearsal)"
say "   [4/5] placed and read back: clinic_health_report.py $(m8 "$G") (backup .bak_S1691_$GFROM)"
PR="$(py "$KDIR/walk_s1691.py" --preview "$G" "$FIN" "$DB")" || restore "[5/5] the live section: $(echo "$PR" | tail -1 | cut -c1-160)"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
say "   [5/5] $(echo "$PR" | head -1 | cut -c1-200)"
say "$KIT: INSTALLED (tomorrow's 08:00 mail opens with the laid-out doctor section). Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
