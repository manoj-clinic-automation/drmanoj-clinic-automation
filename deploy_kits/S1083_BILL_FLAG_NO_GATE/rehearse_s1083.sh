#!/bin/bash
# rehearse_s1083.sh -- kit S1083 on a MADE-UP root (never /root): dry run . red at [4/6] . red at [5/6] . install . again . undo . reinstall .
# undo refused after a later change . a wrong FROM refused.   usage: bash rehearse_s1083.sh <FROM finance dir> <finance.db copy>
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; APPF="$1"; DBC="$2"
R=$(mktemp -d /tmp/s1083_reh_XXXX); PASS=0; FAILN=0
ok() { if [ "$1" = 0 ]; then PASS=$((PASS+1)); echo "PASS $2"; else FAILN=$((FAILN+1)); echo "FAIL $2"; fi; }
mk() { rm -rf "$R/root"; mkdir -p "$R/root/finance" "$R/root/deploy" "$R/root/shared"; cp -r "$APPF"/. "$R/root/finance/"; cp "$DBC" "$R/root/finance/finance.db"; }
printf '#!/bin/bash\necho "$@" >> "$SYSLOG"; exit 0\n' > "$R/fsys"; printf '#!/bin/bash\necho 200\n' > "$R/fhz"; printf '#!/bin/bash\necho 302\n' > "$R/fdoor"; printf '#!/bin/bash\ntrue\n' > "$R/flog"
chmod +x "$R"/f*
export ROOT="$R/root" SYSTEMCTL="$R/fsys" SYSLOG="$R/sys.log" HEALTH_CMD="$R/fhz" DOOR_CMD="$R/fdoor" LOG_CMD="$R/flog"
export LOCK="$R/lock" NAP=0 TMPW="$R" APY="${APY:-python3}" VPY="${VPY:-python3}"
I="$KDIR/install_S1083_BILL_FLAG_NO_GATE.sh"; U="$KDIR/undo_s1083.sh"
same() { for f in order_road.py order_d1053_msg.py porders_s454.py darpan_kal.html; do cmp -s "$APPF/$f" "$R/root/finance/$f" || return 1; done; }
mk; out=$(DRY=1 bash "$I" 2>&1); echo "$out" | grep "\[3/6\]" | cut -c1-200; echo "$out" | grep -q "DRY RUN: every gate" && same; ok $? "dry run: green, nothing written"
mk; out=$(REHEARSE_RED_AT=4 bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same; ok $? "a red at [4/6]: everything put back"
mk; out=$(REHEARSE_RED_AT=5 bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same; ok $? "a red at [5/6]: everything put back"
mk; out=$(bash "$I" 2>&1); echo "$out" | tail -2 | cut -c1-200; echo "$out" | grep -q "INSTALLED" && ! same; ok $? "install (four files placed)"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "ALREADY INSTALLED"; ok $? "again: already installed"
out=$(bash "$U" 2>&1); echo "$out" | tail -1; echo "$out" | grep -q "UNDONE" && same; ok $? "undo: files back"
mk; out=$(bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED"; ok $? "reinstall"
echo "<!-- a later kit -->" >> "$R/root/finance/darpan_kal.html"; out=$(bash "$U" 2>&1); echo "$out" | grep -q "a later change"; ok $? "undo refused after a later change"
mk; echo "# drift" >> "$R/root/finance/order_road.py"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "changed after this kit was built"; ok $? "a wrong FROM refused, nothing placed"
rm -rf "$R"
echo "S1083 rehearsal $PASS/$((PASS+FAILN))"
