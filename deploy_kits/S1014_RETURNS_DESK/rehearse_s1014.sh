#!/bin/bash
# rehearse_s1014.sh -- kit S1014: the installer and undo on a MADE-UP root (never /root): dry run · red at [4/6] · red at [5/6] · install ·
# again (ALREADY INSTALLED) · undo (purchase_return.py aside) · reinstall · undo refused after a later change · a wrong FROM refused ·
# purchase_return.py already there refused.
# usage: bash rehearse_s1014.sh <app dir: the FROM finance files> <finance.db copy>
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; APPF="$1"; DBC="$2"
R=$(mktemp -d /tmp/s1014_reh_XXXX); PASS=0; FAILN=0
ok() { if [ "$1" = 0 ]; then PASS=$((PASS+1)); echo "PASS $2"; else FAILN=$((FAILN+1)); echo "FAIL $2"; fi; }
mk() { rm -rf "$R/root"; mkdir -p "$R/root/finance/spine" "$R/root/deploy" "$R/root/shared"
  cp -r "$APPF"/. "$R/root/finance/"; rm -f "$R/root/finance/purchase_return.py"; cp "$DBC" "$R/root/finance/finance.db"; }
printf '#!/bin/bash\necho "$@" >> "$SYSLOG"; exit 0\n' > "$R/fsys"; printf '#!/bin/bash\n[ "$2" = /finance/healthz ] && echo 200 || echo 302\n' > "$R/fhz"   # as the real gate: 302 when not signed in
printf '#!/bin/bash\necho 302\n' > "$R/fdoor"; printf '#!/bin/bash\ntrue\n' > "$R/flog"; chmod +x "$R"/f*
export ROOT="$R/root" SYSTEMCTL="$R/fsys" SYSLOG="$R/sys.log" HEALTH_CMD="$R/fhz" DOOR_CMD="$R/fdoor" LOG_CMD="$R/flog"
export LOCK="$R/lock" NAP=0 TMPW="$R" APY="${APY:-python3}" VPY="${VPY:-python3}"
I="$KDIR/install_S1014_RETURNS_DESK.sh"; U="$KDIR/undo_s1014.sh"
same() { for f in order_flow.py darpan_kal.html; do cmp -s "$APPF/$f" "$R/root/finance/$f" || return 1; done; [ ! -e "$R/root/finance/purchase_return.py" ]; }
mk; out=$(DRY=1 bash "$I" 2>&1); echo "$out" | tail -1; echo "$out" | grep -q "DRY RUN: every gate" && same; ok $? "dry run: green, nothing written"
for at in 4 5; do mk; out=$(REHEARSE_RED_AT=$at bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same; ok $? "a red at [$at/6]: everything put back"; done
mk; out=$(bash "$I" 2>&1); echo "$out" | tail -1; echo "$out" | grep -q "INSTALLED" && ! same && [ -f "$R/root/finance/purchase_return.py" ]; ok $? "install"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "ALREADY INSTALLED"; ok $? "again: already installed"
out=$(bash "$U" 2>&1); echo "$out" | tail -1; echo "$out" | grep -q "UNDONE" && same; ok $? "undo: every file back, purchase_return.py aside"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED"; ok $? "reinstall"
echo "<!-- a later kit -->" >> "$R/root/finance/darpan_kal.html"; out=$(bash "$U" 2>&1); echo "$out" | grep -q "a later change"; ok $? "undo refused after a later change"
mk; echo "# drift" >> "$R/root/finance/order_flow.py"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "changed after this kit was built" && [ ! -e "$R/root/finance/purchase_return.py" ]; ok $? "a wrong FROM refused, nothing placed"
mk; echo "# x" > "$R/root/finance/purchase_return.py"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "already exists"; ok $? "a purchase_return.py already there refused"
rm -rf "$R"
echo "S1014 rehearsal $PASS/$((PASS+FAILN))"
