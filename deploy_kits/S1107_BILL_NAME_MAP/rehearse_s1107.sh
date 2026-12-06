#!/bin/bash
# rehearse_s1107.sh -- kit S1107 on a MADE-UP root (never /root), a made-up assets.db and a spine rebuilt in the VM: dry run . red at
# [4/6] . red at [5/6] . install . again . undo . reinstall . undo refused after a later change . a changed data_doctor.py refused.
#   usage: bash rehearse_s1107.sh <FROM finance dir> <finance.db copy> <assets.db (made-up)> <spine.db>
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; APPF="$1"; DBC="$2"; ADB="$3"; SPB="$4"
R=$(mktemp -d "${HOME}/s1107_reh_XXXX"); PASS=0; FAILN=0
ok() { if [ "$1" = 0 ]; then PASS=$((PASS+1)); echo "PASS $2"; else FAILN=$((FAILN+1)); echo "FAIL $2"; fi; }
mk() { rm -rf "$R/root"; mkdir -p "$R/root/finance/spine" "$R/root/deploy" "$R/root/shared" "$R/root/assetapp"; cp -r "$APPF"/. "$R/root/finance/"; rm -f "$R/root/finance/bill_name.py"* "$R/root/finance/"*.bak_S1107_*
  cp "$DBC" "$R/root/finance/finance.db"; cp "$ADB" "$R/root/assetapp/assets.db"; cp "$SPB" "$R/root/finance/spine/spine.db"; }
export ROOT="$R/root" LOCK="$R/lock" LEARN_LOCK="$R/learn.lock" TMPW="$R" APY="${APY:-python3}" VPY="${VPY:-python3}"
I="$KDIR/install_S1107_BILL_NAME_MAP.sh"; U="$KDIR/undo_s1107.sh"
same() { [ ! -e "$R/root/finance/bill_name.py" ] && [ "$(md5sum "$R/root/finance/item_check.py" | cut -c1-8)" = d3527b1f ] && [ "$(md5sum "$R/root/finance/item_name.py" | cut -c1-8)" = 8cf1987d ] && [ "$(md5sum "$R/root/finance/names_learn.py" | cut -c1-8)" = a66bac35 ]; }
mk; out=$(DRY=1 bash "$I" 2>&1); echo "$out" | grep "\[3/6\]" | cut -c1-200; echo "$out" | grep -q "DRY RUN: every gate" && same; ok $? "dry run: green, nothing written"
mk; out=$(REHEARSE_RED_AT=4 bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same; ok $? "a red at [4/6]: everything put back"
mk; out=$(REHEARSE_RED_AT=5 bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same; ok $? "a red at [5/6]: everything put back"
mk; out=$(bash "$I" 2>&1); echo "$out" | grep -E "\[5/6\]|      the nightly|\[6/6\]" | cut -c1-220; echo "$out" | grep -q "INSTALLED" && ! same; ok $? "install (three files + one new)"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "ALREADY INSTALLED"; ok $? "again: already installed"
out=$(bash "$U" 2>&1); echo "$out" | tail -1; echo "$out" | grep -q "UNDONE" && same; ok $? "undo: three files back, bill_name.py set aside"
mk; out=$(bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED"; ok $? "reinstall"
echo "# a later kit" >> "$R/root/finance/item_name.py"; out=$(bash "$U" 2>&1); echo "$out" | grep -q "a later change"; ok $? "undo refused after a later change"
mk; echo "# drift" >> "$R/root/finance/data_doctor.py"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "changed after this kit was built" && same; ok $? "a changed data_doctor.py refused, nothing placed"
rm -rf "$R"
echo "S1107 rehearsal $PASS/$((PASS+FAILN))"
