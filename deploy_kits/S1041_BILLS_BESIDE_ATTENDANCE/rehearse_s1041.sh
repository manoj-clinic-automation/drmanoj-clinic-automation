#!/bin/bash
# rehearse_s1041.sh -- kit S1041: the installer and undo on a MADE-UP root (never /root): dry run · red at [4/6] · red at [5/6] · install ·
# again · undo · reinstall · undo refused after a later change · a wrong FROM refused.
# usage: bash rehearse_s1041.sh <FROM finance dir (with spine/)> <FROM staff_register dir> <finance.db copy> <DUTY_MAP.json>
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; APPF="$1"; APPS="$2"; DBC="$3"; DMC="$4"
R=$(mktemp -d /tmp/s1041_reh_XXXX); PASS=0; FAILN=0
ok() { if [ "$1" = 0 ]; then PASS=$((PASS+1)); echo "PASS $2"; else FAILN=$((FAILN+1)); echo "FAIL $2"; fi; }
mk() { rm -rf "$R/root"; mkdir -p "$R/root/finance" "$R/root/staff_register" "$R/root/deploy" "$R/root/shared"
  cp -r "$APPF"/. "$R/root/finance/"; cp "$APPS"/att_correction.py "$R/root/staff_register/"; cp "$DBC" "$R/root/finance/finance.db"; }
printf '#!/bin/bash\necho "$@" >> "$SYSLOG"; exit 0\n' > "$R/fsys"; printf '#!/bin/bash\necho 200\n' > "$R/fhz"; printf '#!/bin/bash\necho 302\n' > "$R/fdoor"; printf '#!/bin/bash\ntrue\n' > "$R/flog"
chmod +x "$R"/f*
export ROOT="$R/root" SYSTEMCTL="$R/fsys" SYSLOG="$R/sys.log" HEALTH_CMD="$R/fhz" DOOR_CMD="$R/fdoor" LOG_CMD="$R/flog" DMAP="$DMC"
export LOCK="$R/lock" NAP=0 TMPW="$R" APY="${APY:-python3}" VPY="${VPY:-python3}"
I="$KDIR/install_S1041_BILLS_BESIDE_ATTENDANCE.sh"; U="$KDIR/undo_s1041.sh"
same() { for f in aaj_duties.json aaj_seed.py purchase_statement.py; do cmp -s "$APPF/$f" "$R/root/finance/$f" || return 1; done; cmp -s "$APPS/att_correction.py" "$R/root/staff_register/att_correction.py"; }
mk; out=$(DRY=1 bash "$I" 2>&1); echo "$out" | grep "\[3/6\]"; echo "$out" | grep -q "DRY RUN: every gate" && same; ok $? "dry run: green, nothing written"
mk; out=$(REHEARSE_RED_AT=4 bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same; ok $? "a red at [4/6]: everything put back"
mk; out=$(REHEARSE_RED_AT=5 bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same; ok $? "a red at [5/6]: everything put back"
mk; out=$(bash "$I" 2>&1); echo "$out" | tail -3; echo "$out" | grep -q "INSTALLED" && ! same; ok $? "install (four files placed)"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "ALREADY INSTALLED"; ok $? "again: already installed"
out=$(bash "$U" 2>&1); echo "$out" | tail -1; echo "$out" | grep -q "UNDONE" && same; ok $? "undo: files back"
mk; out=$(bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED"; ok $? "reinstall"
echo "# a later kit" >> "$R/root/finance/aaj_seed.py"; out=$(bash "$U" 2>&1); echo "$out" | grep -q "a later change"; ok $? "undo refused after a later change"
mk; echo "# drift" >> "$R/root/staff_register/att_correction.py"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "changed after this kit was built"; ok $? "a wrong FROM refused, nothing placed"
rm -rf "$R"
echo "S1041 rehearsal $PASS/$((PASS+FAILN))"
