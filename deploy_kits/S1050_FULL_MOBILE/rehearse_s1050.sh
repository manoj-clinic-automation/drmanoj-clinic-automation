#!/bin/bash
# rehearse_s1050.sh -- kit S1050: the installer and undo on a MADE-UP root (never /root): dry run · red at [4/6] · [5/6] · install ·
# again (ALREADY INSTALLED) · undo · reinstall · undo refused after a later change · a wrong FROM refused · the lock released.
# usage: bash rehearse_s1050.sh <the live followup_tracker folder (*.py, push_patient_join.py at FROM)> <the live finance folder> <a database copy>
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; LIVE="$1"; FINL="$2"; DB="$3"
R=$(mktemp -d "${REH_BASE:-/tmp}/s1050_reh_XXXX"); PASS=0; FAILN=0
ok() { if [ "$1" = 0 ]; then PASS=$((PASS+1)); echo "PASS $2"; else FAILN=$((FAILN+1)); echo "FAIL $2"; fi; }
mk() { rm -rf "$R/root"; mkdir -p "$R/root/deploy" "$R/root/followup_tracker" "$R/root/finance"; \cp -p "$LIVE"/*.py "$R/root/followup_tracker/"
  \cp -p "$FINL"/finance_patient_sync.py "$R/root/finance/"; cp "$DB" "$R/root/finance/finance.db"; }
printf '#!/bin/bash\ncp "$DBF" "$1"\n' > "$R/fdb"; printf '#!/bin/bash\necho "push stood in (rehearsal)"\n' > "$R/fpush"; chmod +x "$R"/f*
export ROOT="$R/root" DBCOPY_CMD="$R/fdb" PUSH_CMD="$R/fpush" DBF="$R/root/finance/finance.db" LOCK="$R/lock" TMPW="$R" VPY="${VPY:-python3}" TPY="${TPY:-python3}"
I="$KDIR/install_S1050_FULL_MOBILE.sh"; U="$KDIR/undo_s1050.sh"
same() { cmp -s "$LIVE/push_patient_join.py" "$R/root/followup_tracker/push_patient_join.py"; }
mk; out=$(DRY=1 bash "$I" 2>&1); echo "$out" | tail -2; echo "$out" | grep -q "DRY RUN: every gate" && same; ok $? "dry run: green, nothing written"
for at in 4 5; do mk; out=$(REHEARSE_RED_AT=$at bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same; ok $? "a red at [$at/6]: the file put back"; done
mk; out=$(bash "$I" 2>&1); echo "$out" | tail -4; echo "$out" | grep -q "INSTALLED" && ! same && echo "$out" | grep -q "push stood in"; ok $? "install: the file, the push step"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "ALREADY INSTALLED"; ok $? "again: already installed"
out=$(bash "$U" 2>&1); echo "$out" | tail -1; echo "$out" | grep -q "UNDONE" && same; ok $? "undo: the file back"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED" && ! same; ok $? "reinstall"
echo "# a later kit" >> "$R/root/followup_tracker/push_patient_join.py"; out=$(bash "$U" 2>&1); echo "$out" | grep -q "a later change"; ok $? "undo refused after a later change"
mk; echo "# drift" >> "$R/root/followup_tracker/push_patient_join.py"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "changed after this kit was built"; ok $? "a wrong FROM refused, nothing placed"
[ ! -e "$R/lock" ]; ok $? "the lock released"
rm -rf "$R"
echo "S1050 rehearsal $PASS/$((PASS+FAILN))"
[ "$FAILN" = 0 ]
