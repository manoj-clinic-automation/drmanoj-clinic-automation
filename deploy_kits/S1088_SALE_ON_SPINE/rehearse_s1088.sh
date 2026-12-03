#!/bin/bash
# rehearse_s1088.sh -- kit S1088 on a MADE-UP root (never /root): dry run . red at [4/6] . red at [5/6] . install . again . undo .
# reinstall . undo refused after a later change . a wrong FROM refused.
# usage: bash rehearse_s1088.sh <live-shaped finance dir (with spine/)> <db copy> <spine.db copy>
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; APPF="$1"; DBC="$2"; SPC="$3"
R=$(mktemp -d /tmp/s1088_reh_XXXX); PASS=0; FAILN=0
ok() { if [ "$1" = 0 ]; then PASS=$((PASS+1)); echo "PASS $2"; else FAILN=$((FAILN+1)); echo "FAIL $2"; fi; }
mk() { rm -rf "$R/root"; mkdir -p "$R/root/finance/spine" "$R/root/deploy"; cp -r "$APPF"/. "$R/root/finance/"
  cp "$DBC" "$R/root/finance/finance.db"; cp "$SPC" "$R/root/finance/spine/spine.db"; }
export ROOT="$R/root" LOCK="$R/lock" TMPW="$R" APY="${APY:-python3}"
I="$KDIR/install_S1088_SALE_ON_SPINE.sh"; U="$KDIR/undo_s1088.sh"
F0=$(md5sum "$APPF/sale_attribution.py" | cut -c1-32)
k20() { python3 -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); print(int('k20' in [r[1] for r in c.execute('PRAGMA table_info(sale_line_discount)')]))" "$R/root/finance/finance.db"; }
clean() { [ "$(md5sum "$R/root/finance/sale_attribution.py" | cut -c1-32)" = "$F0" ] && [ "$(k20)" = 0 ] && [ ! -e "$R/lock" ]; }
mk; out=$(DRY=1 bash "$I" 2>&1); echo "$out" | grep "\[3/6\]" | cut -c1-200; echo "$out" | grep -q "DRY RUN: every gate" && clean; ok $? "dry run: green, nothing written"
mk; out=$(REHEARSE_RED_AT=4 bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && clean; ok $? "a red at [4/6]: the file back"
mk; out=$(REHEARSE_RED_AT=5 bash "$I" 2>&1); echo "$out" | grep "derived tables" | cut -c1-160; echo "$out" | grep -q "RED after placing" && clean; ok $? "a red at [5/6] (after the live build): the file back, the tables rebuilt by the old file"
mk; out=$(bash "$I" 2>&1); echo "$out" | grep -E "\[5/6\]|\[6/6\]" | cut -c1-200; echo "$out" | grep -q "INSTALLED" && [ "$(k20)" = 1 ]; ok $? "install (the file + the first live build, k20 on every line)"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "ALREADY INSTALLED"; ok $? "again: already installed"
out=$(bash "$U" 2>&1); echo "$out" | tail -1 | cut -c1-200; echo "$out" | grep -q "UNDONE" && clean; ok $? "undo: the old file back, its tables rebuilt"
mk; out=$(bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED"; ok $? "reinstall"
echo "# a later kit" >> "$R/root/finance/sale_attribution.py"; out=$(bash "$U" 2>&1); echo "$out" | grep -q "a later change"; ok $? "undo refused after a later change"
mk; echo "# someone's" >> "$R/root/finance/sale_attribution.py"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "STOP, nothing installed" && grep -q "# someone's" "$R/root/finance/sale_attribution.py"; ok $? "a sale_attribution.py not at its FROM pin refused, nothing placed"
rm -rf "$R"
echo "S1088 rehearsal $PASS/$((PASS+FAILN))"
