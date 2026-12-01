#!/bin/bash
# rehearse_s1048.sh -- kit S1048: the installer and undo on a MADE-UP root (never /root): dry run · red at [4/6] · red at [5/6] · install ·
# again (ALREADY INSTALLED) · undo · reinstall · undo refused after a later change · a wrong FROM refused · an amir_visit.py already there refused.
# usage: [ONLY="1 2 .."] bash rehearse_s1048.sh <app dir: the FROM finance files> <finance.db copy>
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; APPF="$1"; DBC="$2"
R=$(mktemp -d /tmp/s1048_reh_XXXX); PASS=0; FAILN=0
ok() { if [ "$1" = 0 ]; then PASS=$((PASS+1)); echo "PASS $2"; else FAILN=$((FAILN+1)); echo "FAIL $2"; fi; }
mk() { rm -rf "$R/root"; mkdir -p "$R/root/finance/spine" "$R/root/deploy" "$R/root/shared"
  cp -r "$APPF"/. "$R/root/finance/"; rm -f "$R/root/finance/amir_visit.py"; cp "$DBC" "$R/root/finance/finance.db"; }
printf '#!/bin/bash\necho "$@" >> "$SYSLOG"; exit 0\n' > "$R/fsys"; printf '#!/bin/bash\necho 200\n' > "$R/fhz"; printf '#!/bin/bash\necho 302\n' > "$R/fdoor"; printf '#!/bin/bash\ntrue\n' > "$R/flog"
chmod +x "$R"/f*
export ROOT="$R/root" SYSTEMCTL="$R/fsys" SYSLOG="$R/sys.log" HEALTH_CMD="$R/fhz" DOOR_CMD="$R/fdoor" LOG_CMD="$R/flog"
export LOCK="$R/lock" NAP=0 TMPW="$R" APY="${APY:-python3}" VPY="${VPY:-python3}"
I="$KDIR/install_S1048_AMIR_VISIT_REPORT.sh"; U="$KDIR/undo_s1048.sh"
same() { for f in owner_notice.py amir_day.py supplier_msg.py; do cmp -s "$APPF/$f" "$R/root/finance/$f" || return 1; done
  [ ! -e "$R/root/finance/amir_visit.py" ]; }
st() { case " ${ONLY:-1 2 3 4 5 6} " in *" $1 "*) return 0;; *) return 1;; esac; }
if st 1; then mk; out=$(DRY=1 bash "$I" 2>&1); echo "$out" | tail -1; echo "$out" | grep -q "DRY RUN: every gate" && same; ok $? "dry run: green, nothing written"; fi
if st 2; then mk; out=$(REHEARSE_RED_AT=4 bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same; ok $? "a red at [4/6]: everything put back"; fi
if st 3; then mk; out=$(REHEARSE_RED_AT=5 bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same; ok $? "a red at [5/6]: everything put back"; fi
if st 4; then mk; out=$(bash "$I" 2>&1); echo "$out" | tail -3; echo "$out" | grep -q "INSTALLED" && ! same; ok $? "install (four files placed)"
  out=$(bash "$I" 2>&1); echo "$out" | grep -q "ALREADY INSTALLED"; ok $? "again: already installed"
  out=$(bash "$U" 2>&1); echo "$out" | tail -1; echo "$out" | grep -q "UNDONE" && same; ok $? "undo: files back, amir_visit.py gone"; fi
if st 5; then mk; out=$(bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED"; ok $? "reinstall"
  echo "# a later kit" >> "$R/root/finance/owner_notice.py"; out=$(bash "$U" 2>&1); echo "$out" | grep -q "a later change"; ok $? "undo refused after a later change"; fi
if st 6; then mk; echo "# drift" >> "$R/root/finance/amir_day.py"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "changed after this kit was built" && [ ! -e "$R/root/finance/amir_visit.py" ]; ok $? "a wrong FROM refused, nothing placed"
  mk; echo "# someone's" > "$R/root/finance/amir_visit.py"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "already exists"; ok $? "an amir_visit.py already there refused"; fi
rm -rf "$R"
echo "S1048 rehearsal $PASS/$((PASS+FAILN))"
