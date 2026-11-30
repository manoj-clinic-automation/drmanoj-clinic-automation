#!/bin/bash
# rehearse_s1010.sh -- kit S1010: the installer and undo on a MADE-UP root (never /root): dry run · red at [4/6] · red at [5/6] · install ·
# again (ALREADY INSTALLED) · undo · reinstall · undo refused after a later change · a wrong FROM refused.
# usage: bash rehearse_s1010.sh <app dir: the FROM finance files> <finance.db copy> <spine.db>
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; APPF="$1"; DBC="$2"; SPC="$3"
R=$(mktemp -d /tmp/s1010_reh_XXXX); PASS=0; FAILN=0
ok() { if [ "$1" = 0 ]; then PASS=$((PASS+1)); echo "PASS $2"; else FAILN=$((FAILN+1)); echo "FAIL $2"; fi; }
mk() { rm -rf "$R/root"; mkdir -p "$R/root/finance/spine" "$R/root/deploy" "$R/root/shared"
  cp -r "$APPF"/. "$R/root/finance/"; cp "$DBC" "$R/root/finance/finance.db"; cp "$SPC" "$R/root/finance/spine/spine.db"; }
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
export ROOT="$R/root" SYSTEMCTL="$R/fsys" SYSLOG="$R/sys.log" HEALTH_CMD="$R/fhz" DOOR_CMD="$R/fdoor" LOG_CMD="$R/flog"
export LOCK="$R/lock" NAP=0 TMPW="$R" APY="${APY:-python3}" VPY="${VPY:-python3}"
I="$KDIR/install_S1010_SYSORDER_FIRST.sh"; U="$KDIR/undo_s1010.sh"
same() { for f in order_today.py darpan_kal.py darpan_kal.html; do cmp -s "$APPF/$f" "$R/root/finance/$f" || return 1; done; }
mk; out=$(DRY=1 bash "$I" 2>&1); echo "$out" | tail -1; echo "$out" | grep -q "DRY RUN: every gate" && same; ok $? "dry run: green, nothing written"
for at in 4 5; do mk; out=$(REHEARSE_RED_AT=$at bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same; ok $? "a red at [$at/6]: everything put back"; done
mk; out=$(bash "$I" 2>&1); echo "$out" | tail -1; echo "$out" | grep -q "INSTALLED" && ! same; ok $? "install"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "ALREADY INSTALLED"; ok $? "again: already installed"
out=$(bash "$U" 2>&1); echo "$out" | tail -1; echo "$out" | grep -q "UNDONE" && same; ok $? "undo: every file back"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED"; ok $? "reinstall"
echo "<!-- a later kit -->" >> "$R/root/finance/darpan_kal.html"; out=$(bash "$U" 2>&1); echo "$out" | grep -q "a later change"; ok $? "undo refused after a later change"
mk; echo "# drift" >> "$R/root/finance/darpan_kal.py"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "changed after this kit was built" && cmp -s "$APPF/order_today.py" "$R/root/finance/order_today.py"; ok $? "a wrong FROM refused, nothing placed"
rm -rf "$R"
echo "S1010 rehearsal $PASS/$((PASS+FAILN))"
