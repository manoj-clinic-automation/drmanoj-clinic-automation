#!/bin/bash
# rehearse_s1632.sh -- the installer of S1632_DOCTOR_MAILS on a made-up root (never the server). Usage:
#   bash rehearse_s1632.sh <folder holding the LIVE finance files (doctor_core.py, doctor_probe.py, job_marks.py, pulse_mark.sh,
#                           google_mail_read.py and the rest) and crontab.txt (marked)>
# Proves: DRY changes nothing (the four walks run for real); the install places both files and the one line; a second run says ALREADY;
# --undo takes the line out and puts both back; a forced red at [4/6] and [5/6] and a kill at [4/6] and [5/6] put everything back;
# a file changed since the build stops before anything is touched. Prints RESULT rehearse_s1632 n/m.
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; LIVE="$(cd "$1" && pwd)"
R="$(mktemp -d "${TMPDIR:-/tmp}/reh1632.XXXXXX")"; N=0; OK=0
t() { N=$((N+1)); if [ "$2" = 0 ]; then OK=$((OK+1)); echo "  ok   $1"; else echo "  FAIL $1 ${3:-}"; fi; }
m8() { md5sum "$1" 2>/dev/null | cut -c1-8; }
fresh() {
  rm -rf "$R/root"; mkdir -p "$R/root/finance" "$R/deploy"
  \cp "$LIVE"/*.py "$LIVE/pulse_mark.sh" "$R/root/finance/"; chmod 755 "$R/root/finance/pulse_mark.sh"
  \cp "$LIVE/crontab.txt" "$R/crontab.txt"
  printf '#!/bin/sh\nif [ "$1" = "-l" ]; then exec cat %s; fi\ncat "$1" > %s\n' "$R/crontab.txt" "$R/crontab.txt" > "$R/crontab"; chmod 755 "$R/crontab"
}
run() { env ROOT="$R/root" SPY="$(command -v python3)" LOCK="$R/deploy/.lock" SYSTEMCTL=true CRONTAB="$R/crontab" \
  HEALTH_CMD="echo 200" LOG_CMD="echo clean" NAP=0 TMPROOT="$R" "$@" bash "$KDIR/install_S1632_DOCTOR_MAILS.sh" ${ARG:-} 2>&1; }
fast() { printf '#!/bin/sh\n[ "$1" = new ] && echo "RESULT w 1/1" || echo "RESULT w 0/1"\n' > "$R/w.sh"; chmod 755 "$R/w.sh"; echo "$R/w.sh"; }
pin() { awk -v f="$1" '$2==f{print substr($1,1,8)}' "$KDIR/TO_PINS.md5"; }
C="$R/root/finance/doctor_core.py"; P="$R/root/finance/doctor_probe.py"
from_ok() { [ "$(m8 "$C")" = d01a1bb1 ] && [ "$(m8 "$P")" = b48e21a2 ] && ! grep -q S1632_DOCTOR_MAILS "$R/crontab.txt"; }
to_ok() { [ "$(m8 "$C")" = "$(pin doctor_core.py)" ] && [ "$(m8 "$P")" = "$(pin doctor_probe.py)" ] && [ "$(grep -c '# S1632_DOCTOR_MAILS' "$R/crontab.txt")" = 1 ]; }

fresh; O="$(run DRY=1)"; from_ok; t "DRY: nothing changed" $? "$(echo "$O" | tail -3)"
echo "$O" | grep -q "DRY ok" && echo "$O" | grep -q "S1627 [0-9]* . S1623 [0-9]* . S1624 [0-9]*"; t "DRY: walk_s1632 green, control red, the three older walks no worse" $? "$(echo "$O" | grep -E '\[3/6\]|!!' | head -3)"
fresh; O="$(run WALK_CMD="$(fast)")"; to_ok; t "the install: both files placed, the one line in" $? "$(echo "$O" | tail -5)"
grep -F 'doctor_probe.py --mails' "$R/crontab.txt" | grep -q ' ; /root/finance/pulse_mark.sh doctor_probe.py.3 $? # S1632_DOCTOR_MAILS$'; t "the line carries the run mark doctor_probe.py.3" $?
echo "$O" | grep -q "INSTALLED"; t "it says INSTALLED" $?
[ ! -d "$R/deploy/.lock" ]; t "the lock released" $?
O="$(run WALK_CMD="$(fast)")"; echo "$O" | grep -q "ALREADY in place"; t "a second run: ALREADY in place" $? "$(echo "$O" | tail -2)"
O="$(ARG=--undo run)"; from_ok; t "--undo: the line out, both back" $? "$(echo "$O" | tail -3)"
fresh; O="$(run WALK_CMD="$(fast)" FORCE_RED_AT=4)"; from_ok; t "forced red at [4/6]: all put back" $? "$(echo "$O" | tail -3)"
fresh; O="$(run WALK_CMD="$(fast)" FORCE_RED_AT=5)"; from_ok; t "forced red at [5/6]: all put back, the line out" $? "$(echo "$O" | tail -3)"
fresh; O="$(run WALK_CMD="$(fast)" FORCE_KILL_AT=4)"; from_ok; t "killed at [4/6]: all put back" $? "$(echo "$O" | tail -3)"
fresh; O="$(run WALK_CMD="$(fast)" FORCE_KILL_AT=5)"; from_ok; t "killed at [5/6] (the line in): all put back" $? "$(echo "$O" | tail -3)"
fresh; echo "# changed" >> "$C"; O="$(run WALK_CMD="$(fast)")"; [ "$(m8 "$P")" = b48e21a2 ] && ! grep -q S1632_DOCTOR_MAILS "$R/crontab.txt" && echo "$O" | grep -q "changed after this kit was built"
t "a file changed since the build: stopped, nothing touched" $? "$(echo "$O" | tail -2)"
rm -rf "$R"
echo "RESULT rehearse_s1632 $OK/$N"
