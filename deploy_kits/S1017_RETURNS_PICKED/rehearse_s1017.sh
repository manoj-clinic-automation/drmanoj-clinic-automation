#!/bin/bash
# rehearse_s1017.sh -- kit S1017: the installer and undo on a MADE-UP root (never /root): dry run · red at [4/6] · red at [5/6] · install ·
# again (ALREADY INSTALLED) · undo · reinstall · undo refused after a later change · a wrong FROM refused.
# usage: bash rehearse_s1017.sh <live tree: finance/ assetapp/ shared/ at FROM> <finance.db copy> <repo dir holding deploy_kits/S1014_RETURNS_DESK and S973_VOUCHER_SCANS>
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; LIVE="$1"; DBC="$2"; RP="$3"
R=$(mktemp -d /tmp/s1017_reh_XXXX); PASS=0; FAILN=0
ok() { if [ "$1" = 0 ]; then PASS=$((PASS+1)); echo "PASS $2"; else FAILN=$((FAILN+1)); echo "FAIL $2"; fi; }
mk() { rm -rf "$R/root"; mkdir -p "$R/root/deploy"; cp -r "$LIVE/finance" "$LIVE/assetapp" "$LIVE/shared" "$R/root/"; cp "$DBC" "$R/root/finance/finance.db"; }
printf '#!/bin/bash\necho "$@" >> "$SYSLOG"; exit 0\n' > "$R/fsys"
printf '#!/bin/bash\n{ [ "$2" = /finance/healthz ] || [ "$2" = /healthz ]; } && echo 200 || echo 302\n' > "$R/fhz"   # as the real gate: 302 when not signed in
printf '#!/bin/bash\necho 302\n' > "$R/fdoor"; printf '#!/bin/bash\ntrue\n' > "$R/flog"; chmod +x "$R"/f*
export ROOT="$R/root" SYSTEMCTL="$R/fsys" SYSLOG="$R/sys.log" HEALTH_CMD="$R/fhz" DOOR_CMD="$R/fdoor" LOG_CMD="$R/flog" REPO="$RP"
export LOCK="$R/lock" NAP=0 TMPW="$R" APY="${APY:-python3}" VPY="${VPY:-python3}"
I="$KDIR/install_S1017_RETURNS_PICKED.sh"; U="$KDIR/undo_s1017.sh"
FL="finance/purchase_return.py finance/scan_register.py finance/amir_day.py finance/purchase_app.py finance/voucher_scan.py assetapp/claude_reader.py"
same() { for f in $FL; do cmp -s "$LIVE/$f" "$R/root/$f" || return 1; done; }
mk; out=$(DRY=1 bash "$I" 2>&1); echo "$out" | tail -2; echo "$out" | grep -q "DRY RUN: every gate" && same; ok $? "dry run: green, nothing written"
for at in 4 5; do mk; out=$(REHEARSE_RED_AT=$at bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same; ok $? "a red at [$at/6]: everything put back"; done
mk; out=$(bash "$I" 2>&1); echo "$out" | tail -1; echo "$out" | grep -q "INSTALLED" && ! same; ok $? "install"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "ALREADY INSTALLED"; ok $? "again: already installed"
out=$(bash "$U" 2>&1); echo "$out" | tail -1; echo "$out" | grep -q "UNDONE" && same; ok $? "undo: every file back"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED"; ok $? "reinstall"
echo "# a later kit" >> "$R/root/finance/voucher_scan.py"; out=$(bash "$U" 2>&1); echo "$out" | grep -q "a later change"; ok $? "undo refused after a later change"
mk; echo "# drift" >> "$R/root/finance/amir_day.py"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "changed after this kit was built" && cmp -s "$LIVE/finance/purchase_return.py" "$R/root/finance/purchase_return.py"; ok $? "a wrong FROM refused, nothing placed"
rm -rf "$R"
echo "S1017 rehearsal $PASS/$((PASS+FAILN))"
