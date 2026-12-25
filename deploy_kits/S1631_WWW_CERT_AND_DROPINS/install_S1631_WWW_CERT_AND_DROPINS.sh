#!/bin/bash
# install_S1631_WWW_CERT_AND_DROPINS.sh -- S1631 (the parent, S777, 25-Dec-2026; his "build" 21:00 and the entry point's F-2435 + F-2331).
#   (1) 'reception' is people too (his 20:56: Shivani's and Alisha's phones were not getting the evening Docterz-export messages):
#       /root/portal/callback_clock.py 8e88b685 -> TO_PINS. A message for the login 'reception' also goes to the reception staff at the
#       clinic now (punched in, not out; the roster when the machine is silent) -- every sender that uses the call-back clock's road
#       (the evening export check, the morning match, the morning lines, the pharmacy alerts, the call-back clock itself).
#   (2) F-2331: /root/state_backup/clinic_state_backup.py f699c687 -> TO_PINS. Every /etc/systemd/system/<unit>.d/*.conf, found at run
#       time, into the encrypted state bundle (shape/systemd/dropins/<unit>.d/<file>).
#   (3) the job pulse judges a cron line only from when it first stood in the crontab (S1627's doctor_probe.py was called 'missed' for
#       a 20:12 slot before its line existed): /root/finance/job_marks.py 31b56c1b -> TO_PINS, and /root/finance/pulse/.seen.json written
#       (every marked line as old as the marks; S1627's two lines from 20:25 25-Dec).
#   (4) F-2435: www.drmanojagarwal.com's certificate -- to/www_cert.py --fix: one certificate for both names through acme.sh
#       (Let's Encrypt production), landed by cert_land.py. Its own step, last: a stop or a failure there changes nothing else.
#   [1/6] kit sums  [2/6] the ground  [3/6] walk_s1631 green on the TO, red on the live files; S1624's walk no worse on the new
#   job_marks  [4/6] backup, place, read back, compile, the record  [5/6] portal + finance restarted, health, the log, the three reads
#   [6/6] the www certificate; the doctor's runs; the fixed findings recorded.
#   Any red in [4/6]-[5/6]: everything put back.   DRY=1: [1]-[3].
#   --undo: bash /root/deploy/repo/deploy_kits/S1631_WWW_CERT_AND_DROPINS/install_S1631_WWW_CERT_AND_DROPINS.sh --undo
#   (the certificate is not undone: cert_land.py keeps its own backups beside the files; acme.sh's folder copy is /root/deploy/s1631_acme_*.tgz)
set -u
KIT="S1631_WWW_CERT_AND_DROPINS"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; FD="${FD:-$ROOT/finance}"; PD="${PD:-$ROOT/portal}"; SB="${SB:-$ROOT/state_backup}"
SPY="${SPY:-$ROOT/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
CRONTAB="${CRONTAB:-crontab}"; FPORT="${FPORT:-8106}"; FSVC="${FSVC:-clinic-finance}"; RPORT="${RPORT:-8099}"; RSVC="${RSVC:-clinic-portal}"
SYSD="${SYSD:-/etc/systemd/system}"; W24="${W24:-$KDIR/../S1624_JOB_PULSE/walk_s1624.py}"
A="$PD/callback_clock.py"; AFROM=8e88b685; B="$SB/clinic_state_backup.py"; BFROM=f699c687; C="$FD/job_marks.py"; CFROM=31b56c1b
SEEN="$FD/pulse/.seen.json"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1631_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; SEEN_MADE=0; FINISHED=0; T0="$(date +%s)"
pin() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
ATO="$(pin callback_clock.py)"; BTO="$(pin clinic_state_backup.py)"; CTO="$(pin job_marks.py)"
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
m8() { m5 "$1" | cut -c1-8; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
plog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$RSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
swap_in() { local t="$(dirname "$3")/.$(basename "$3").s1631"; \cp "$1" "$t" && chmod --reference="$2" "$t" && chown --reference="$2" "$t" && mv -f "$t" "$3"; }
py() { (cd "$SCR" && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 TZ=Asia/Kolkata timeout "${PY_TIMEOUT:-600}" "$SPY" -W ignore -B "$@" 2>&1); }
one_back() { local f="$1" from="$2"
  [ "$(m8 "$f")" = "$from" ] && return 0
  if [ "$(m8 "$f.bak_S1631_$from")" = "$from" ] && swap_in "$f.bak_S1631_$from" "$f.bak_S1631_$from" "$f" && [ "$(m8 "$f")" = "$from" ]; then
    say "   $(basename "$f") back: $from"; return 0; fi
  say "   !! $(basename "$f") NOT back: $(m8 "$f")"; return 1; }
files_back() { local ok=0; one_back "$A" "$AFROM" || ok=1; one_back "$B" "$BFROM" || ok=1; one_back "$C" "$CFROM" || ok=1
  if [ "$SEEN_MADE" = 1 ]; then rm -f "$SEEN"; SEEN_MADE=0; fi; return $ok; }
restarts() { local x; for x in "$RSVC" "$FSVC"; do "$SYSTEMCTL" restart "$x" || true; done; }
healths() { echo "portal $(wait200 "$RPORT" /portal/health) . finance $(wait200 "$FPORT" /finance/healthz)"; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; files_back && CHANGED=0; restarts; say "   restarted: $(healths). Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; files_back; restarts; fi
  release; rm -rf "${SCR:?}"; rm -f "$PD/.callback_clock.py.s1631" "$SB/.clinic_state_backup.py.s1631" "$FD/.job_marks.py.s1631"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
allgreen() { echo "$1" | grep -E '^RESULT ' | tail -1 | awk '{split($3,a,"/"); exit !(a[1]==a[2] && a[2]>0)}'; }
passed() { echo "$1" | grep -E '^RESULT ' | tail -1 | awk '{split($3,a,"/"); print a[1]+0}'; }
is_in() { [ "$(m5 "$A")" = "$ATO" ] && [ "$(m5 "$B")" = "$BTO" ] && [ "$(m5 "$C")" = "$CTO" ]; }

if [ "${1:-}" = "--undo" ]; then
  is_in || { [ "$(m8 "$A")" = "$AFROM" ] && [ "$(m8 "$B")" = "$BFROM" ] && [ "$(m8 "$C")" = "$CFROM" ] && { say "-- $KIT is not installed; nothing to undo"; exit 0; }; }
  for p in "$A:$AFROM" "$B:$BFROM" "$C:$CFROM"; do f="${p%:*}"; fr="${p##*:}"
    [ "$(m8 "$f")" = "$fr" ] || [ "$(m8 "$f.bak_S1631_$fr")" = "$fr" ] || stop "!! --undo: the backup of $(basename "$f") is not $fr - not undoing. Tell Claude."; done
  take_lock "--undo:" undo; CHANGED=1; SEEN_MADE=1; T0="$(date +%s)"
  files_back || { restarts; release; say "!! --undo incomplete - tell Claude"; exit 1; }
  CHANGED=0; restarts; HH="$(healths)"; FINISHED=1; release
  echo "$HH" | grep -qE "(portal|finance) [^2]" && { say "!! --undo: put back but $HH - tell Claude"; exit 1; }
  say "$KIT: UNDONE (callback_clock.py $AFROM . clinic_state_backup.py $BFROM . job_marks.py $CFROM back . the record removed; $HH). The certificate stays."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/6] KIT_ID.txt names another kit - nothing installed"
for f in callback_clock.py clinic_state_backup.py job_marks.py www_cert.py; do [ -n "$(pin $f)" ] && [ "$(m5 "$KDIR/to/$f")" = "$(pin $f)" ] || stop "!! [1/6] to/$f is not as built - nothing installed"; done
say "   [1/6] kit sums ok"
[ -x "$SPY" ] || stop "!! [2/6] $SPY is not there - STOP. Tell Claude."
if is_in; then say "   the three files are already this kit's - going on to the certificate (step 6)"; ALREADY=1; else ALREADY=0
  [ "$(m8 "$A")" = "$AFROM" ] || stop "!! [2/6] $A is $(m8 "$A"), not $AFROM - it changed after this kit was built. Nothing changed. Tell Claude."
  [ "$(m8 "$B")" = "$BFROM" ] || stop "!! [2/6] $B is $(m8 "$B"), not $BFROM - it changed after this kit was built. Nothing changed. Tell Claude."
  [ "$(m8 "$C")" = "$CFROM" ] || stop "!! [2/6] $C is $(m8 "$C"), not $CFROM - it changed after this kit was built. Nothing changed. Tell Claude."
  [ -f "$PD/presence.py" ] || stop "!! [2/6] $PD/presence.py is not there - nothing changed. Tell Claude."
  [ -d "$FD/pulse" ] && [ -f "$FD/pulse/.since" ] || stop "!! [2/6] the job pulse's marks have not begun ($FD/pulse/.since) - nothing changed. Tell Claude."
  "$CRONTAB" -l > "$SCR/c0.txt" 2>/dev/null || stop "!! [2/6] the crontab could not be read - nothing changed. Tell Claude."
  say "   [2/6] the ground: callback_clock.py $AFROM . clinic_state_backup.py $BFROM . job_marks.py $CFROM . the marks begun"
  for f in callback_clock.py clinic_state_backup.py job_marks.py www_cert.py; do
    py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$KDIR/to/$f" "$SCR/c.pyc" >/dev/null || stop "!! [3/6] to/$f does not compile here - nothing installed"; done
  mkdir -p "$SCR/wn" "$SCR/wl"; \cp "$KDIR"/to/*.py "$SCR/wn/"; \cp "$PD/presence.py" "$SCR/wn/"; \cp "$PD/presence.py" "$A" "$B" "$C" "$SCR/wl/"
  if [ -n "${WALK_CMD:-}" ]; then W="$($WALK_CMD new)"; WC="$($WALK_CMD old)"; else W="$(py "$KDIR/walk_s1631.py" "$SCR/wn")"; WC="$(py "$KDIR/walk_s1631.py" "$SCR/wl")"; fi
  allgreen "$W" || { echo "$W" | grep -E "FAIL" | head -6 | cut -c1-200; stop "!! [3/6] walk_s1631 is not all green here - nothing installed. Send a photo to Claude."; }
  allgreen "$WC" && stop "!! [3/6] the control (walk_s1631 on the live files) did not go red - nothing installed"
  if [ -z "${WALK_CMD:-}" ] && [ -f "$W24" ]; then
    mkdir -p "$SCR/j_new" "$SCR/j_old"; for d in j_new j_old; do \cp "$FD/pulse_mark.sh" "$FD/doctor_core.py" "$SCR/$d/"; done
    \cp "$KDIR/to/job_marks.py" "$SCR/j_new/"; \cp "$C" "$SCR/j_old/"
    J1="$(py "$W24" "$SCR/j_new" "$SCR/c0.txt")"; J0="$(py "$W24" "$SCR/j_old" "$SCR/c0.txt")"
    [ "$(passed "$J1")" -ge "$(passed "$J0")" ] && [ "$(passed "$J0")" -gt 0 ] || { echo "$J1" | grep FAIL | head -4 | cut -c1-180
      stop "!! [3/6] S1624's walk passes fewer checks on the new job_marks.py ($(passed "$J1")) than on the live one ($(passed "$J0")) - nothing installed"; }
    J24="S1624's walk $(passed "$J1") on the new job_marks (live $(passed "$J0"))"
  else J24="S1624's walk not run"; fi
  say "   [3/6] $(echo "$W" | grep '^RESULT' | tail -1) on the new files; control red; $J24"
  [ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

  take_lock "[4/6]" install
  for p in "$A:$AFROM" "$B:$BFROM" "$C:$CFROM"; do f="${p%:*}"; fr="${p##*:}"
    \cp -p "$f" "$f.bak_S1631_$fr" && chmod 600 "$f.bak_S1631_$fr" && [ "$(m8 "$f.bak_S1631_$fr")" = "$fr" ] || stop "!! [4/6] the backup of $(basename "$f") did not read back - nothing placed"; done
  CHANGED=1
  swap_in "$KDIR/to/callback_clock.py" "$A" "$A" && [ "$(m5 "$A")" = "$ATO" ] || restore "[4/6] callback_clock.py did not read back"
  swap_in "$KDIR/to/clinic_state_backup.py" "$B" "$B" && [ "$(m5 "$B")" = "$BTO" ] || restore "[4/6] clinic_state_backup.py did not read back"
  swap_in "$KDIR/to/job_marks.py" "$C" "$C" && [ "$(m5 "$C")" = "$CTO" ] || restore "[4/6] job_marks.py did not read back"
  for f in "$A" "$B" "$C"; do py -c 'import py_compile,sys; py_compile.compile(sys.argv[1], cfile=sys.argv[2], doraise=True)' "$f" "$SCR/c.pyc" >/dev/null || restore "[4/6] $(basename "$f") does not compile in place"; done
  [ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
  if [ ! -e "$SEEN" ]; then
    R="$(cd "$FD" && py -c '
import datetime as dt, sys
sys.path.insert(0, sys.argv[1]); import job_marks as J
m = {}
for raw in J.crontab_text().split("\n"):
    mm = J.MARK_RE.search(raw)
    if mm and J.split_line(raw) is not None and J.ours(raw):
        m[mm.group(2)] = 0
t = int((dt.datetime(2026, 12, 25, 20, 25) - J.IST - dt.datetime(1970, 1, 1)).total_seconds())
late = [k for k in ("doctor_probe.py", "doctor_probe.py.2") if k in m and not J.read_pulse(k)]
for k in late:
    m[k] = t
print("RECORD %d %d %s" % (len(m), len(late), "ok" if (m and J.write_seen(m)) else "NOT written"))
' "$FD")"
    echo "$R" | grep -q "^RECORD [1-9][0-9]* [0-9] ok" || restore "[4/6] the record $SEEN was not written: ${R:0:200}"
    SEEN_MADE=1; RW="the record: $(echo "$R" | awk '/^RECORD/{print $2" lines, "$3" of S1627 from 20:25"}')"
  else RW="the record was already there"; fi
  [ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
  say "   [4/6] placed and read back: callback_clock.py $(m8 "$A") . clinic_state_backup.py $(m8 "$B") . job_marks.py $(m8 "$C") (backups .bak_S1631_*); $RW"
  [ "${FORCE_KILL_AT:-}" = "5" ] && kill -TERM $$
  T0="$(date +%s)"; restarts; HH="$(healths)"
  echo "$HH" | grep -qE "(portal|finance) [^2]" && restore "[5/6] after the restart: $HH"
  sleep "${NAP:-3}"
  bad=$( { slog | grep -iE "Traceback|NOT mounted|NOT loaded"; plog | grep -E "Traceback"; } | head -3)
  [ -z "$bad" ] || restore "[5/6] the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
  L1="$(py "$C" --list)"; echo "$L1" | grep -qE "Traceback|Error:|No such file|can't open" && restore "[5/6] job_marks.py --list: $(echo "$L1" | grep -E "Traceback|Error:|No such file|can't open" | head -1 | cut -c1-140)"
  NJ="$(echo "$L1" | grep -c ' due ')"; [ "$NJ" -ge 1 ] || restore "[5/6] job_marks.py --list lists no job"
  R2="$(py -c '
import glob, os, shutil, sys, tempfile
sys.path.insert(0, sys.argv[1]); import clinic_state_backup as B
d = tempfile.mkdtemp(); os.makedirs(os.path.join(d, "schema")); g = B.Gathered()
B.CRONTAB_CMD = ["true"]
B._gather_shape({"SYSTEMD_DIR": sys.argv[2]}, d, g)
got = sorted(os.path.relpath(os.path.join(r, f), os.path.join(d, "systemd", "dropins")) for r, _x, fs in os.walk(os.path.join(d, "systemd", "dropins")) for f in fs)
want = sorted(os.path.relpath(p, sys.argv[2]) for p in glob.glob(os.path.join(sys.argv[2], "*.d", "*.conf"))
              if not os.path.basename(os.path.dirname(p)).lower().startswith(B.DROPIN_SKIP) and not B.is_secret(os.path.basename(p)))
shutil.rmtree(d)
print("DROPINS %d %d %s" % (len(got), len(want), "same" if got == want else "DIFFER"))
' "$SB" "$SYSD" | grep '^DROPINS')"
  echo "$R2" | grep -q "^DROPINS [0-9]* [0-9]* same$" || restore "[5/6] the drop-ins read: ${R2:-nothing}"
  R3="$(py -c '
import sys; sys.path.insert(0, sys.argv[1]); import callback_clock as CB
w = CB.with_reception_people(["shavez", "reception"]); h, why = CB._people_now(["shivani", "alisha"], CB.now_ist())
print("RECEP %d %s %s" % (len(w) - 2, "ok" if w[:2] == ["shavez", "reception"] else "BAD", why.replace(" ", "_")))
' "$PD" | grep '^RECEP')"
  echo "$R3" | grep -q "^RECEP [0-9]* ok " || restore "[5/6] the reception read: ${R3:-nothing}"
  [ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/6] forced red (rehearsal)"
  FINISHED=1; CHANGED=0; release
  say "   [5/6] restarted $(TZ=Asia/Kolkata date '+%H:%M IST'): $HH . the log clean . the job list reads ($NJ lines) . drop-ins in the bundle's shape: $(echo "$R2" | awk '{print $2}') (all of them) . reception staff at the clinic now: $(echo "$R3" | awk '{print $2" ("$4")"}' | tr '_' ' ')"
fi

# [6/6] the www certificate -- its own step; nothing above is undone by it
FIXED_AT="$(TZ=Asia/Kolkata date '+%Y-%m-%d %H:%M')"
if [ -n "${CERT_CMD:-}" ]; then CO="$($CERT_CMD)"; CR=$?; else CO="$(cd "$SCR" && TZ=Asia/Kolkata timeout 1200 "$SPY" -B "$KDIR/to/www_cert.py" --fix 2>&1)"; CR=$?; fi
echo "$CO" | sed 's/^/   /' | tail -14
case "$CR" in 0) CW="the www certificate: right";; 3) CW="the www certificate: STOPPED, nothing changed (the reason above)";; *) CW="the www certificate: NOT done (put back; the reason above)";; esac
if [ -z "${CERT_CMD:-}" ]; then
  S1="$(cd "$FD" && TZ=Asia/Kolkata timeout 300 "$SPY" -B doctor_probe.py --sites 2>&1 | tail -1)"
  N1="$(cd "$FD" && TZ=Asia/Kolkata "$SPY" -B doctor_core.py --run 2>&1 | tail -1)"
  [ "$CR" = 0 ] && (cd "$FD" && "$SPY" -B doctor_core.py --fixed sites "the website (www)" --kit "$KIT" --since "$FIXED_AT" >/dev/null 2>&1)
  (cd "$FD" && "$SPY" -B doctor_core.py --fixed jobs "doctor_probe.py" --kit "$KIT" --since "$FIXED_AT" >/dev/null 2>&1)
  say "   [6/6] $CW . sites: ${S1:0:300}"
  say "         the doctor's run: ${N1:0:400}"
else say "   [6/6] $CW"; fi
say "   ON: https://followup.dr-manoj.in/finance/console#s-doctor"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
