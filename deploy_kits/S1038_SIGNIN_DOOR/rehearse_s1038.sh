#!/bin/bash
# rehearse_s1038.sh -- kit S1038: the installer and undo on a MADE-UP root (never /root): dry run · red at [4/6] · red at [5/6] ·
# install · again (ALREADY INSTALLED) · undo · reinstall · undo refused after a later change · a wrong FROM refused · signin_guard.py
# already there refused · the lock released.
# usage: bash rehearse_s1038.sh <a folder holding portal/ staff_register/ wa/ with the live files (at FROM)>   (VPY = a python with flask)
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; LIVE="$1"
R=$(mktemp -d /tmp/s1038_reh_XXXX); PASS=0; FAILN=0
ok() { if [ "$1" = 0 ]; then PASS=$((PASS+1)); echo "PASS $2"; else FAILN=$((FAILN+1)); echo "FAIL $2"; fi; }
mk() { rm -rf "$R/root"; mkdir -p "$R/root/deploy"; \cp -rp "$LIVE/portal" "$LIVE/staff_register" "$LIVE/wa" "$R/root/"
  printf '{"epoch": 1, "roles": ["doctor"], "users": {"manoj": {"active": true, "role": "doctor", "salt": "00", "hash": "00"}}}' > "$R/root/portal/clinic_users.json"; }
printf '#!/bin/bash\n[ "$1" = is-active ] && { echo active; exit 0; }\necho "$@" >> "$SYSLOG"; exit 0\n' > "$R/fsys"
printf '#!/bin/bash\necho 200\n' > "$R/fhz"; printf '#!/bin/bash\ntrue\n' > "$R/flog"; chmod +x "$R"/f*
export ROOT="$R/root" SYSTEMCTL="$R/fsys" SYSLOG="$R/sys.log" HEALTH_CMD="$R/fhz" LOG_CMD="$R/flog"
export PROBE=0 LOCK="$R/lock" NAP=0 TMPW="$R" VPY="${VPY:-python3}" CLINIC_USERS_FILE="$R/root/portal/clinic_users.json" SIGNIN_LOG_DB="$R/root/portal/signin_log.db"
I="$KDIR/install_S1038_SIGNIN_DOOR.sh"; U="$KDIR/undo_s1038.sh"
same() { for f in portal/clinic_users.py portal/clinic_sso.py portal/portal.py staff_register/staff_register.py wa/clinic_health_report.py; do
  cmp -s "$LIVE/$f" "$R/root/$f" || return 1; done; [ ! -e "$R/root/portal/signin_guard.py" ]; }
mk; out=$(DRY=1 bash "$I" 2>&1); echo "$out" | tail -2; echo "$out" | grep -q "DRY RUN: every gate" && same; ok $? "dry run: green, nothing written"
for at in 4 5; do mk; out=$(REHEARSE_RED_AT=$at bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same; ok $? "a red at [$at/6]: put back, signin_guard.py set aside"; done
mk; out=$(bash "$I" 2>&1); echo "$out" | tail -3; echo "$out" | grep -q "INSTALLED" && ! same; ok $? "install"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "ALREADY INSTALLED"; ok $? "again: already installed"
out=$(bash "$U" 2>&1); echo "$out" | tail -1; echo "$out" | grep -q "UNDONE" && same; ok $? "undo: the files back, signin_guard.py set aside"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED"; ok $? "reinstall (the set-aside copy does not block it)"
echo "# a later kit" >> "$R/root/portal/portal.py"; out=$(bash "$U" 2>&1); echo "$out" | grep -q "a later change"; ok $? "undo refused after a later change"
mk; echo "# drift" >> "$R/root/wa/clinic_health_report.py"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "changed after this kit was built"; ok $? "a wrong FROM refused, nothing placed"
mk; echo "# someone's" > "$R/root/portal/signin_guard.py"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "already exists"; ok $? "a signin_guard.py already there refused"
[ ! -e "$R/lock" ]; ok $? "the lock released"
rm -rf "$R"
echo "S1038 rehearsal $PASS/$((PASS+FAILN))"
[ "$FAILN" = 0 ]
