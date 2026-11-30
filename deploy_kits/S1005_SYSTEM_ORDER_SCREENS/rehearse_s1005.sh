#!/bin/bash
# rehearse_s1005.sh -- kit S1005: the installer and undo on a MADE-UP root (never /root): dry run · red at [4/6] · red at [5/6] · red after
# the crontab line · install · again (ALREADY INSTALLED) · undo · reinstall · a wrong FROM refused · undo refused after a later change.
# usage: bash rehearse_s1005.sh <app dir: the FROM finance files> <portal.py FROM> <finance.db copy> <spine.db>
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; APPF="$1"; PORF="$2"; DBC="$3"; SPC="$4"
R=$(mktemp -d /tmp/s1005_reh_XXXX); PASS=0; FAILN=0
ok() { if [ "$1" = 0 ]; then PASS=$((PASS+1)); echo "PASS $2"; else FAILN=$((FAILN+1)); echo "FAIL $2"; fi; }
mk() { rm -rf "$R/root"; mkdir -p "$R/root/finance/spine" "$R/root/portal" "$R/root/deploy" "$R/root/shared"
  cp -r "$APPF"/. "$R/root/finance/"; rm -f "$R/root/finance/order_today.py"; cp "$PORF" "$R/root/portal/portal.py"; cp "$DBC" "$R/root/finance/finance.db"; cp "$SPC" "$R/root/finance/spine/spine.db"
  : > "$R/cron"; echo "0 3 * * * true # existing" > "$R/cron"; }
cat > "$R/fcron" <<'C'
#!/bin/bash
if [ "${1:-}" = "-l" ]; then cat "$CRONF"; elif [ "${1:-}" = "-" ]; then cat > "$CRONF.new" && mv -f "$CRONF.new" "$CRONF"; fi   # as crontab does: never truncated while read
C
cat > "$R/fsys" <<'C'
#!/bin/bash
echo "$@" >> "$SYSLOG"; exit 0
C
cat > "$R/fhz" <<'C'
#!/bin/bash
echo 200
C
cat > "$R/fdoor" <<'C'
#!/bin/bash
echo 302
C
cat > "$R/flog" <<'C'
#!/bin/bash
true
C
chmod +x "$R"/f*
export ROOT="$R/root" CRONTAB="$R/fcron" CRONF="$R/cron" SYSTEMCTL="$R/fsys" SYSLOG="$R/sys.log" HEALTH_CMD="$R/fhz" DOOR_CMD="$R/fdoor" LOG_CMD="$R/flog"
export LOCK="$R/lock" NAP=0 TMPW="$R" APY="${APY:-python3}" VPY="${VPY:-python3}"
I="$KDIR/install_S1005_SYSTEM_ORDER_SCREENS.sh"; U="$KDIR/undo_s1005.sh"
same() { for f in finance/order_flow.py finance/darpan_kal.py finance/darpan_kal.html finance/finance_ui/finance_approvals.html finance/sanjeevni_approvals.py; do cmp -s "$APPF/$f" "$R/root/$f" 2>/dev/null || cmp -s "$APPF/${f#finance/}" "$R/root/$f" || return 1; done; cmp -s "$PORF" "$R/root/portal/portal.py" && [ ! -e "$R/root/finance/order_today.py" ] && ! grep -q S1005_ORDER_PUSH "$R/cron"; }
mk; out=$(DRY=1 bash "$I" 2>&1); echo "$out" | tail -1; echo "$out" | grep -q "DRY RUN: every gate" && same; ok $? "dry run: green, nothing written"
for at in 4 5 6; do mk; out=$(REHEARSE_RED_AT=$at bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same; ok $? "a red at [$at/6]: everything put back"; done
mk; out=$(bash "$I" 2>&1); echo "$out" | tail -1; echo "$out" | grep -q "INSTALLED" && grep -q S1005_ORDER_PUSH "$R/cron" && [ -f "$R/root/finance/order_today.py" ]; ok $? "install"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "ALREADY INSTALLED"; ok $? "again: already installed"
out=$(bash "$U" 2>&1); echo "$out" | tail -1; echo "$out" | grep -q "UNDONE" && same; ok $? "undo: every file back, the line out"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED"; ok $? "reinstall"
echo "# a later kit" >> "$R/root/finance/darpan_kal.html"; out=$(bash "$U" 2>&1); echo "$out" | grep -q "a later change"; ok $? "undo refused after a later change"
mk; echo "# drift" >> "$R/root/finance/order_flow.py"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "changed after this kit was built" && [ ! -e "$R/root/finance/order_today.py" ]; ok $? "a wrong FROM refused, nothing placed"
rm -rf "$R"
echo "S1005 rehearsal $PASS/$((PASS+FAILN))"
