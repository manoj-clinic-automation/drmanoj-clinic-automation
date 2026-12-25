#!/bin/bash
# install_S1632_DOCTOR_MAILS.sh -- S1632 (the parent, S777, 25-Dec-2026; the doctor plan's D8 (d); his "Next" 21:49). One more check on the
#   Doctor card -- mails: today's Daily Clinic Report, Clinic Accounts daily and UPI reconciliation mails (the Apps Scripts), each by its time
#   (13:00 / 13:15 / 13:30; they come ~11:39 / ~11:53 / ~12:04, calibrated 16-25 Dec). Gmail asked READ-ONLY through google_mail_read.py's
#   own token: by subject, from the account itself, Trash included; only each message's date (never a body or a snippet).
#   /root/finance/doctor_core.py d01a1bb1 (S1627) -> TO_PINS (+ check 'mails') . /root/finance/doctor_probe.py b48e21a2 (S1627) -> TO_PINS
#   (+ --mails) . crontab +1 line (# S1632_DOCTOR_MAILS, hourly :47, carrying S1624's run mark).
#   [1/6] kit sums  [2/6] the ground  [3/6] walk_s1632 green on the TO, RED on the live files; S1627's, S1623's and S1624's walks no worse
#   on the new files  [4/6] backup, place, read back, compile  [5/6] the line in, read back; clinic-finance restarted, health, the log, the
#   doors  [6/6] the probe's first run, the doctor's run.   Any red after [4/6]: everything put back (the line taken out by its tag).
#   DRY=1: [1]-[3].  --undo: bash /root/deploy/repo/deploy_kits/S1632_DOCTOR_MAILS/install_S1632_DOCTOR_MAILS.sh --undo
set -u
KIT="S1632_DOCTOR_MAILS"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"
SPY="${SPY:-$ROOT/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
CRONTAB="${CRONTAB:-crontab}"; FPORT="${FPORT:-8106}"; FSVC="${FSVC:-clinic-finance}"
C="$FD/doctor_core.py"; CFROM=d01a1bb1; P="$FD/doctor_probe.py"; PFROM=b48e21a2; TAG="# $KIT"
L1="47 * * * * cd /root/finance && mkdir -p logs && TZ=Asia/Kolkata flock -n /tmp/s1632_mails.lock /root/wa/venv/bin/python3 -B doctor_probe.py --mails >> /root/finance/logs/doctor_probe.log 2>&1 ; /root/finance/pulse_mark.sh doctor_probe.py.3 \$? $TAG"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1632_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; CRON_IN=0; FINISHED=0; T0="$(date +%s)"
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
CTO="$(pin doctor_core.py)"; PTO="$(pin doctor_probe.py)"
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
swap_in() { local t="$(dirname "$3")/.$(basename "$3").s1632"; \cp "$1" "$t" && chmod --reference="$2" "$t" && chown --reference="$2" "$t" && mv -f "$t" "$3"; }
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-1200}" "$SPY" -W ignore -B "$@" 2>&1); }
ntag() { grep -c -F "$TAG" "$1" 2>/dev/null || true; }
nmarks() { grep -c ' ; /root/finance/pulse_mark.sh [A-Za-z0-9._-]* \$?' "$1" 2>/dev/null || true; }
cron_back() { "$CRONTAB" -l > "$SCR/c_now.txt" 2>/dev/null || { say "   !! the crontab could not be read"; return 1; }
  [ "$(ntag "$SCR/c_now.txt")" = 0 ] && { say "   crontab: no $KIT line in it"; return 0; }
  grep -v -F "$TAG" "$SCR/c_now.txt" > "$SCR/c_back.txt"; "$CRONTAB" "$SCR/c_back.txt" && "$CRONTAB" -l > "$SCR/c_rb.txt" && [ "$(ntag "$SCR/c_rb.txt")" = 0 ] &&
    { say "   crontab back: the $KIT line taken out"; return 0; }
  say "   !! the crontab still carries a $KIT line - tell Claude"; return 1; }
one_back() { local f="$1" from="$2"
  [ "$(m8 "$f")" = "$from" ] && return 0
  if [ "$(m8 "$f.bak_S1632_$from")" = "$from" ] && swap_in "$f.bak_S1632_$from" "$f.bak_S1632_$from" "$f" && [ "$(m8 "$f")" = "$from" ]; then
    say "   $(basename "$f") back: $from"; return 0; fi
  say "   !! $(basename "$f") NOT back: $(m8 "$f")"; return 1; }
put_back() { local ok=0; if [ "$CRON_IN" = 1 ]; then cron_back || ok=1; fi; [ "$ok" = 0 ] && CRON_IN=0
  one_back "$C" "$CFROM" || ok=1; one_back "$P" "$PFROM" || ok=1; [ "$ok" = 0 ] && CHANGED=0; return $ok; }
restarts() { "$SYSTEMCTL" restart "$FSVC" || true; }
healths() { echo "finance $(wait200 "$FPORT" /finance/healthz)"; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; restarts; say "   restarted: $(healths). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && { [ "$CHANGED" = 1 ] || [ "$CRON_IN" = 1 ]; }; then say "!! the run ended before its proof - putting back"; put_back; restarts; fi
  release; rm -rf "${SCR:?}"; rm -f "$FD/.doctor_core.py.s1632" "$FD/.doctor_probe.py.s1632"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
allgreen() { echo "$1" | grep -E '^RESULT ' | tail -1 | awk '{split($3,a,"/"); exit !(a[1]==a[2] && a[2]>0)}'; }
passed() { echo "$1" | grep -E '^RESULT ' | tail -1 | awk '{split($3,a,"/"); print a[1]+0}'; }
layf() { mkdir -p "$1"; \cp -p "$FD"/*.py "$FD/pulse_mark.sh" "$1/" 2>/dev/null
  find "$1" -maxdepth 1 \( -iname '*config*' -o -iname '*secret*' -o -iname '*keys*' -o -name '*.db*' \) -type f -delete; }
is_in() { [ "$(m5 "$C")" = "$CTO" ] && [ "$(m5 "$P")" = "$PTO" ] && [ "$(ntag "$SCR/c0.txt")" = 1 ]; }

if [ "${1:-}" = "--undo" ]; then
  "$CRONTAB" -l > "$SCR/c0.txt" 2>/dev/null || stop "!! --undo: the crontab could not be read - not undoing. Tell Claude."
  if [ "$(m8 "$C")" = "$CFROM" ] && [ "$(m8 "$P")" = "$PFROM" ] && [ "$(ntag "$SCR/c0.txt")" = 0 ]; then say "-- $KIT is not installed; nothing to undo"; exit 0; fi
  for p in "$C:$CFROM" "$P:$PFROM"; do f="${p%:*}"; fr="${p##*:}"
    [ "$(m8 "$f")" = "$fr" ] || [ "$(m8 "$f.bak_S1632_$fr")" = "$fr" ] || stop "!! --undo: the backup of $(basename "$f") is not $fr - not undoing. Tell Claude."; done
  take_lock "--undo:" undo; CHANGED=1; CRON_IN=1; T0="$(date +%s)"
  put_back || { restarts; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  restarts; HH="$(healths)"; FINISHED=1; release
  echo "$HH" | grep -qE "finance [^2]" && { say "!! --undo: put back but $HH - tell Claude"; exit 1; }
  say "$KIT: UNDONE (the crontab line out . doctor_core.py $CFROM . doctor_probe.py $PFROM back; $HH)."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/6] KIT_ID.txt names another kit - nothing installed"
for f in doctor_core.py doctor_probe.py; do [ -n "$(pin $f)" ] && [ "$(m5 "$KDIR/to/$f")" = "$(pin $f)" ] || stop "!! [1/6] to/$f is not as built - nothing installed"; done
say "   [1/6] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/6] $SPY is not there - STOP. Tell Claude."
"$CRONTAB" -l > "$SCR/c0.txt" 2>/dev/null || stop "!! [2/6] the crontab could not be read - nothing changed. Tell Claude."
is_in && { say "$KIT: ALREADY in place - nothing to do"; exit 0; }
[ "$(ntag "$SCR/c0.txt")" = 0 ] || stop "!! [2/6] the crontab already carries a $KIT line but the files are not this kit's - nothing changed. Tell Claude."
[ "$(nmarks "$SCR/c0.txt")" -ge 100 ] && [ -x "$FD/pulse_mark.sh" ] || stop "!! [2/6] S1624_JOB_PULSE is not in (the crontab carries $(nmarks "$SCR/c0.txt") marks) - nothing changed."
grep -q 'pulse_mark.sh doctor_probe.py.3 ' "$SCR/c0.txt" && stop "!! [2/6] a mark key doctor_probe.py.3 is already taken in the crontab - nothing changed. Tell Claude."
[ "$(m8 "$C")" = "$CFROM" ] || stop "!! [2/6] $C is $(m8 "$C"), not $CFROM - it changed after this kit was built. Nothing changed. Tell Claude."
[ "$(m8 "$P")" = "$PFROM" ] || stop "!! [2/6] $P is $(m8 "$P"), not $PFROM - it changed after this kit was built. Nothing changed. Tell Claude."
[ -f "$FD/google_mail_read.py" ] || stop "!! [2/6] $FD/google_mail_read.py (S863, the Gmail token's reader) is not there - nothing changed. Tell Claude."
say "   [2/6] the ground: doctor_core.py $CFROM . doctor_probe.py $PFROM . S1624's marks in ($(nmarks "$SCR/c0.txt")) . google_mail_read.py there"
for f in doctor_core.py doctor_probe.py; do
  py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$KDIR/to/$f" "$SCR/c.pyc" >/dev/null || stop "!! [3/6] to/$f does not compile here - nothing installed"; done
layf "$SCR/fnew"; layf "$SCR/fref"; \cp "$KDIR"/to/* "$SCR/fnew/"
if [ -n "${WALK_CMD:-}" ]; then W="$($WALK_CMD new)"; WC="$($WALK_CMD old)"; R27="RESULT x 1/1"; R27o="$R27"; R23="$R27"; R23o="$R27"; R24="$R27"; R24o="$R27"; else
  W="$(py "$KDIR/walk_s1632.py" "$SCR/fnew")"; WC="$(py "$KDIR/walk_s1632.py" "$SCR/fref")"
  K="$KDIR/.."
  R27="$(py "$K/S1627_DOCTOR_WIDE/walk_s1627.py" "$SCR/fnew")"; R27o="$(py "$K/S1627_DOCTOR_WIDE/walk_s1627.py" "$SCR/fref")"
  R23="$(py "$K/S1623_DOCTOR_RING/walk_s1623.py" "$SCR/fnew")"; R23o="$(py "$K/S1623_DOCTOR_RING/walk_s1623.py" "$SCR/fref")"
  R24="$(py "$K/S1624_JOB_PULSE/walk_s1624.py" "$SCR/fnew" "$SCR/c0.txt")"; R24o="$(py "$K/S1624_JOB_PULSE/walk_s1624.py" "$SCR/fref" "$SCR/c0.txt")"; fi
allgreen "$W" || { echo "$W" | grep -E "FAIL" | head -6 | cut -c1-200; stop "!! [3/6] walk_s1632 is not all green here - nothing installed. Send a photo to Claude."; }
allgreen "$WC" && stop "!! [3/6] the control (walk_s1632 on the live files) did not go red - nothing installed"
for pr in "S1627:$(passed "$R27"):$(passed "$R27o")" "S1623:$(passed "$R23"):$(passed "$R23o")" "S1624:$(passed "$R24"):$(passed "$R24o")"; do
  n="${pr#*:}"; new="${n%%:*}"; old="${n##*:}"
  [ "$new" -ge "$old" ] && [ "$old" -gt 0 ] || stop "!! [3/6] ${pr%%:*}'s walk passes fewer checks on the new files ($new) than on the live ones ($old) - nothing installed"; done
printf '%s\n' "$L1" > "$SCR/lines.txt"
"$SPY" -B "$FD/job_marks.py" --syntax "$SCR/lines.txt" >/dev/null 2>&1 || [ -n "${WALK_CMD:-}" ] || stop "!! [3/6] the new line does not parse in sh - nothing installed"
say "   [3/6] $(echo "$W" | grep '^RESULT' | tail -1) on the new files; control red; S1627 $(passed "$R27") . S1623 $(passed "$R23") . S1624 $(passed "$R24") (live: $(passed "$R27o") . $(passed "$R23o") . $(passed "$R24o"))"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/6]" install
for p in "$C:$CFROM" "$P:$PFROM"; do f="${p%:*}"; fr="${p##*:}"
  \cp -p "$f" "$f.bak_S1632_$fr" && chmod 600 "$f.bak_S1632_$fr" && [ "$(m8 "$f.bak_S1632_$fr")" = "$fr" ] || stop "!! [4/6] the backup of $(basename "$f") did not read back - nothing placed"; done
CHANGED=1
swap_in "$KDIR/to/doctor_probe.py" "$P" "$P" && [ "$(m5 "$P")" = "$PTO" ] || restore "[4/6] doctor_probe.py did not read back"
swap_in "$KDIR/to/doctor_core.py" "$C" "$C" && [ "$(m5 "$C")" = "$CTO" ] || restore "[4/6] doctor_core.py did not read back"
for f in "$C" "$P"; do py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$f" "$SCR/c.pyc" >/dev/null || restore "[4/6] $(basename "$f") does not compile in place"; done
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
say "   [4/6] placed and read back: doctor_core.py $(m8 "$C") . doctor_probe.py $(m8 "$P") (backups .bak_S1632_*)"
"$CRONTAB" -l > "$SCR/c3.txt" 2>/dev/null && cmp -s "$SCR/c0.txt" "$SCR/c3.txt" || restore "[5/6] the crontab changed while this kit ran (another kit?)"
CRON_IN=1
{ cat "$SCR/c0.txt"; [ -n "$(tail -c1 "$SCR/c0.txt")" ] && echo; cat "$SCR/lines.txt"; } > "$SCR/c1.txt"
"$CRONTAB" "$SCR/c1.txt" || restore "[5/6] the new crontab was not taken"
"$CRONTAB" -l > "$SCR/c4.txt" 2>/dev/null && cmp -s "$SCR/c1.txt" "$SCR/c4.txt" && [ "$(ntag "$SCR/c4.txt")" = 1 ] || restore "[5/6] the crontab does not read back with the line"
[ "${FORCE_KILL_AT:-}" = "5" ] && kill -TERM $$
T0="$(date +%s)"; restarts; HH="$(healths)"
echo "$HH" | grep -qE "finance [^2]" && restore "[5/6] after the restart: $HH"
sleep "${NAP:-3}"
slog | grep -q "doctor_core mounted S1621" || [ -n "${LOG_CMD:-}" ] || restore "[5/6] the log does not say that doctor_core.py is mounted"
bad=$(slog | grep -iE "Traceback|NOT mounted|NOT loaded" | head -3)
[ -z "$bad" ] || restore "[5/6] the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
for d in /finance/console /finance/console/api/doctor /finance/console/doctor.js /finance/health; do
  c="$(hz "$FPORT" "$d")"; case "$c" in 404|5??|000) restore "[5/6] the door $d answers $c";; esac; done
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/6] forced red (rehearsal)"
FINISHED=1; CHANGED=0; CRON_IN=0; release
say "   [5/6] the line in (# $KIT); restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): $HH . the log clean . the doors answer"
if [ -z "${WALK_CMD:-}" ]; then
  M1="$(cd "$FD" && TZ=Asia/Kolkata timeout 300 "$SPY" -B doctor_probe.py --mails 2>&1 | tail -1)"
  N1="$(cd "$FD" && TZ=Asia/Kolkata "$SPY" -B doctor_core.py --run 2>&1 | tail -1)"
  say "   [6/6] ${M1:0:500}"
  say "         the doctor's run: ${N1:0:500}"
fi
say "   ON: https://followup.dr-manoj.in/finance/console#s-doctor"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
