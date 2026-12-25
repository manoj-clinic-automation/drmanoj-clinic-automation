#!/bin/bash
# rehearse_s1631.sh -- the installer of S1631_WWW_CERT_AND_DROPINS on a made-up root (never the server). Usage:
#   bash rehearse_s1631.sh <folder holding the LIVE bytes: callback_clock.py presence.py clinic_state_backup.py job_marks.py
#                           pulse_mark.sh doctor_core.py crontab.txt>
# Proves: DRY changes nothing; the install places the three files and writes the record; a second run says already in place;
# --undo puts the three back and removes the record; a forced red at [4/6] and at [5/6] and a kill at [4/6] put everything back;
# a file changed since the kit was built stops before anything is touched. Prints RESULT rehearse_s1631 n/m.
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; LIVE="$(cd "$1" && pwd)"
R="$(mktemp -d "${TMPDIR:-/tmp}/reh1631.XXXXXX")"; N=0; OK=0
t() { N=$((N+1)); if [ "$2" = 0 ]; then OK=$((OK+1)); echo "  ok   $1"; else echo "  FAIL $1 ${3:-}"; fi; }
m8() { md5sum "$1" 2>/dev/null | cut -c1-8; }
fresh() {
  rm -rf "$R/root"; mkdir -p "$R/root/finance/pulse" "$R/root/portal" "$R/root/state_backup" "$R/deploy" "$R/sysd/crond.service.d" "$R/sysd/user.slice.d"
  \cp "$LIVE/callback_clock.py" "$LIVE/presence.py" "$R/root/portal/"; \cp "$LIVE/clinic_state_backup.py" "$R/root/state_backup/"
  \cp "$LIVE/job_marks.py" "$LIVE/pulse_mark.sh" "$LIVE/doctor_core.py" "$R/root/finance/"
  echo "$(( $(date +%s) - 7200 ))" > "$R/root/finance/pulse/.since"
  printf '[Service]\nCPUWeight=20\n' > "$R/sysd/crond.service.d/s1479.conf"; printf '[Slice]\nCPUWeight=20\n' > "$R/sysd/user.slice.d/s1479.conf"
  python3 -B "$LIVE/job_marks.py" --mark "$LIVE/crontab.txt" > "$R/crontab.txt" 2>/dev/null
  printf '12 * * * * cd /root/finance && python3 doctor_probe.py --sites ; /root/finance/pulse_mark.sh doctor_probe.py $? # S1627_DOCTOR_WIDE\n' >> "$R/crontab.txt"
  printf '#!/bin/sh\necho WWW_CERT stub done\nexit 0\n' > "$R/cert_ok.sh"; printf '#!/bin/sh\necho WWW_CERT STOPPED stub\nexit 3\n' > "$R/cert_stop.sh"
  chmod 755 "$R/cert_ok.sh" "$R/cert_stop.sh"
  printf '#!/bin/sh\n[ "$1" = "-l" ] && exec cat %s\nexit 1\n' "$R/crontab.txt" > "$R/crontab"; chmod 755 "$R/crontab"
}
run() { env ROOT="$R/root" SPY="$(command -v python3)" LOCK="$R/deploy/.lock" SYSTEMCTL=true CRONTAB="$R/crontab" SYSD="$R/sysd" \
  HEALTH_CMD="echo 200" LOG_CMD="echo clean" NAP=0 TMPROOT="$R" PULSE_CRONTAB="$R/crontab -l" W24="${W24:-/nonexistent}" \
  CERT_CMD="${CERT_CMD:-$R/cert_ok.sh}" "$@" bash "$KDIR/install_S1631_WWW_CERT_AND_DROPINS.sh" ${ARG:-} 2>&1; }
pin() { awk -v f="$1" '$2==f{print substr($1,1,8)}' "$KDIR/TO_PINS.md5"; }
A="$R/root/portal/callback_clock.py"; B="$R/root/state_backup/clinic_state_backup.py"; C="$R/root/finance/job_marks.py"; S="$R/root/finance/pulse/.seen.json"
from_ok() { [ "$(m8 "$A")" = 8e88b685 ] && [ "$(m8 "$B")" = f699c687 ] && [ "$(m8 "$C")" = 31b56c1b ] && [ ! -e "$S" ]; }
to_ok() { [ "$(m8 "$A")" = "$(pin callback_clock.py)" ] && [ "$(m8 "$B")" = "$(pin clinic_state_backup.py)" ] && [ "$(m8 "$C")" = "$(pin job_marks.py)" ] && [ -s "$S" ]; }

fresh; O="$(run DRY=1)"; from_ok; t "DRY: nothing changed" $? "$(echo "$O" | tail -3)"
echo "$O" | grep -q "DRY ok"; t "DRY: walk green, control red" $? "$(echo "$O" | grep -E '!!|FAIL' | head -3)"
fresh; O="$(W24="$KDIR/../S1624_JOB_PULSE/walk_s1624.py" run)"; to_ok; t "the install: the three files placed, the record written" $? "$(echo "$O" | tail -6)"
echo "$O" | grep -q "S1624's walk [0-9]* on the new job_marks"; t "the install ran S1624's walk on the new job_marks and the live one" $? "$(echo "$O" | grep '\[3/6\]')"
echo "$O" | grep -q "drop-ins in the bundle's shape: 2 (all of them)"; t "the drop-ins read: 2 of 2" $? "$(echo "$O" | grep '\[5/6\]')"
echo "$O" | grep -q "INSTALLED"; t "it says INSTALLED" $?
[ ! -d "$R/deploy/.lock" ]; t "the lock released" $?
O="$(run)"; echo "$O" | grep -q "already this kit's"; t "a second run: already in place, only the certificate step" $? "$(echo "$O" | head -3)"
O="$(ARG=--undo run)"; from_ok; t "--undo: the three back, the record removed" $? "$(echo "$O" | tail -3)"
fresh; O="$(run FORCE_RED_AT=4)"; from_ok; t "forced red at [4/6]: all put back" $? "$(echo "$O" | tail -4)"
fresh; O="$(run FORCE_RED_AT=5)"; from_ok; t "forced red at [5/6]: all put back" $? "$(echo "$O" | tail -4)"
fresh; O="$(run FORCE_KILL_AT=4)"; from_ok; t "killed at [4/6]: all put back" $? "$(echo "$O" | tail -4)"
fresh; O="$(run FORCE_KILL_AT=5)"; from_ok; t "killed at [5/6] (the record written): all put back" $? "$(echo "$O" | tail -4)"
fresh; echo "# changed" >> "$A"; O="$(run)"; [ "$(m8 "$B")" = f699c687 ] && [ "$(m8 "$C")" = 31b56c1b ] && [ ! -e "$S" ] && echo "$O" | grep -q "changed after this kit was built"
t "a file changed since the build: stopped, nothing touched" $? "$(echo "$O" | tail -2)"
fresh; O="$(CERT_CMD="$R/cert_stop.sh" run)"; to_ok && echo "$O" | grep -q "STOPPED, nothing changed" && echo "$O" | grep -q INSTALLED
t "a certificate stop changes nothing else: the three stay in" $? "$(echo "$O" | tail -3)"
rm -rf "$R"
echo "RESULT rehearse_s1631 $OK/$N"
