#!/bin/bash
# rehearse_s1026.sh -- kit S1026: the installer and undo on a MADE-UP root (never /root): dry run · red at [4/6] · red at [5/6] · install ·
# again (ALREADY INSTALLED) · undo · reinstall · undo refused after a later change · a wrong FROM refused · the lock released.
# usage: bash rehearse_s1026.sh <a folder holding the five FROM files flat>   (VPY = a python with flask)
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; LIVE="$1"
R=$(mktemp -d /tmp/s1026_reh_XXXX); PASS=0; FAILN=0
ok() { if [ "$1" = 0 ]; then PASS=$((PASS+1)); echo "PASS $2"; else FAILN=$((FAILN+1)); echo "FAIL $2"; fi; }
mk() { rm -rf "$R/root"; mkdir -p "$R/root/deploy" "$R/root/finance" "$R/root/portal"
  \cp -p "$LIVE"/check_screens.py "$LIVE"/owner_console.py "$LIVE"/xray_photo_nudge.py "$LIVE"/xray_day_messages.py "$R/root/finance/"
  \cp -p "$LIVE"/portal.py "$R/root/portal/"
  printf '_s757.attach(_s757_sys.modules[__name__])\n' > "$R/root/finance/records.py"; printf 'def owner_logins(con):\n    return []\n' > "$R/root/finance/desk_money.py"; }
printf '#!/bin/bash\necho "$@" >> "$SYSLOG"; exit 0\n' > "$R/fsys"
printf '#!/bin/bash\ncase "$2" in /finance/healthz|/portal/health) echo 200;; *) echo 302;; esac\n' > "$R/fhz"
printf '#!/bin/bash\necho 302\n' > "$R/fdoor"; printf '#!/bin/bash\ntrue\n' > "$R/flog"; printf '#!/bin/bash\necho "DRY made-up"\n' > "$R/fdry"; chmod +x "$R"/f*
export ROOT="$R/root" SYSTEMCTL="$R/fsys" SYSLOG="$R/sys.log" HEALTH_CMD="$R/fhz" DOOR_CMD="$R/fdoor" LOG_CMD="$R/flog" PUSHDRY_CMD="$R/fdry"
export LOCK="$R/lock" NAP=0 TMPW="$R" VPY="${VPY:-python3}"
I="$KDIR/install_S1026_OPEN_AT_ITEM.sh"; U="$KDIR/undo_s1026.sh"
same() { for f in check_screens.py owner_console.py xray_photo_nudge.py xray_day_messages.py; do cmp -s "$LIVE/$f" "$R/root/finance/$f" || return 1; done; cmp -s "$LIVE/portal.py" "$R/root/portal/portal.py"; }
mk; out=$(DRY=1 bash "$I" 2>&1); echo "$out" | tail -2; echo "$out" | grep -q "DRY RUN: every gate" && same; ok $? "dry run: green, nothing written"
for at in 4 5; do mk; out=$(REHEARSE_RED_AT=$at bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same; ok $? "a red at [$at/6]: all five put back"; done
mk; out=$(bash "$I" 2>&1); echo "$out" | tail -1; echo "$out" | grep -q "INSTALLED" && ! same; ok $? "install"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "ALREADY INSTALLED"; ok $? "again: already installed"
out=$(bash "$U" 2>&1); echo "$out" | tail -1; echo "$out" | grep -q "UNDONE" && same; ok $? "undo: all five back"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED"; ok $? "reinstall"
echo "# a later kit" >> "$R/root/portal/portal.py"; out=$(bash "$U" 2>&1); echo "$out" | grep -q "a later change"; ok $? "undo refused after a later change"
mk; echo "# drift" >> "$R/root/finance/xray_day_messages.py"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "changed after this kit was built"; ok $? "a wrong FROM refused, nothing placed"
[ ! -e "$R/lock" ]; ok $? "the lock released"
grep -q "restart clinic-portal" "$R/sys.log"; ok $? "the portal restarted with finance"
rm -rf "$R"
echo "S1026 rehearsal $PASS/$((PASS+FAILN))"
[ "$FAILN" = 0 ]
