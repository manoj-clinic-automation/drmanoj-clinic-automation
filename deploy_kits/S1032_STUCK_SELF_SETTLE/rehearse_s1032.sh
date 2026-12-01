#!/bin/bash
# rehearse_s1032.sh -- kit S1032: the installer and undo on a MADE-UP root (never /root): dry run · red at [4/6] · [5/6] · [6/6] (after
# the crontab line) · install · again (ALREADY INSTALLED) · undo · reinstall · undo refused after a later change · a wrong FROM refused ·
# a strange xray_settle.py refused · the lock released. The crontab is a file here (a stand-in crontab command).
# usage: bash rehearse_s1032.sh <live finance folder: *.py + freshness_legs.json at FROM> <finance.db copy>   (VPY = a python with flask)
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; LIVE="$1"; DBC="$2"
R=$(mktemp -d "${REH_BASE:-/tmp}/s1032_reh_XXXX"); PASS=0; FAILN=0
ok() { if [ "$1" = 0 ]; then PASS=$((PASS+1)); echo "PASS $2"; else FAILN=$((FAILN+1)); echo "FAIL $2"; fi; }
mk() { rm -rf "$R/root"; mkdir -p "$R/root/deploy" "$R/root/finance"; \cp -p "$LIVE"/*.py "$LIVE"/freshness_legs.json "$R/root/finance/"
       rm -f "$R/root/finance/xray_settle.py"; cp "$DBC" "$R/root/finance/finance.db"
       printf '# m h dom mon dow command\n15 3 * * * /bin/true # an older line\n' > "$R/cron.txt"; }
printf '#!/bin/bash\necho "$@" >> "$SYSLOG"; exit 0\n' > "$R/fsys"
printf '#!/bin/bash\n[ "$2" = /finance/healthz ] && echo 200 || echo 302\n' > "$R/fhz"
printf '#!/bin/bash\necho 302\n' > "$R/fdoor"; printf '#!/bin/bash\ntrue\n' > "$R/flog"
printf '#!/bin/bash\nif [ "$1" = -l ]; then [ -f "$CRONF" ] && cat "$CRONF"; exit $?; fi\nif [ "$1" = - ]; then cat > "$CRONF"; exit 0; fi\nexit 2\n' > "$R/fcron"
chmod +x "$R"/f*
export ROOT="$R/root" SYSTEMCTL="$R/fsys" SYSLOG="$R/sys.log" HEALTH_CMD="$R/fhz" DOOR_CMD="$R/fdoor" LOG_CMD="$R/flog"
export CRONTAB="$R/fcron" CRONF="$R/cron.txt" LOCK="$R/lock" NAP=0 TMPW="$R" VPY="${VPY:-python3}"
I="$KDIR/install_S1032_STUCK_SELF_SETTLE.sh"; U="$KDIR/undo_s1032.sh"
FL="finance/records.py finance/records_drive.py finance/freshness_legs.json"
same() { for f in $FL; do cmp -s "$LIVE/$(basename "$f")" "$R/root/$f" || return 1; done; [ ! -e "$R/root/finance/xray_settle.py" ]; }
cron0() { [ "$(grep -c S1032_XRAY_SETTLE "$R/cron.txt")" = 0 ] && grep -q "an older line" "$R/cron.txt"; }
cron1() { [ "$(grep -c S1032_XRAY_SETTLE "$R/cron.txt")" = 1 ] && grep -q "an older line" "$R/cron.txt"; }
mk; out=$(DRY=1 bash "$I" 2>&1); echo "$out" | tail -2; echo "$out" | grep -q "DRY RUN: every gate" && same && cron0; ok $? "dry run: green, nothing written (files, crontab)"
for at in 4 5 6; do mk; out=$(REHEARSE_RED_AT=$at bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same && cron0; ok $? "a red at [$at/6]: every file, xray_settle.py and the crontab put back"; done
mk; out=$(bash "$I" 2>&1); echo "$out" | tail -3; echo "$out" | grep -q "INSTALLED" && ! same && cron1; ok $? "install: the files, the crontab line once"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "ALREADY INSTALLED" && cron1; ok $? "again: already installed, the crontab line still once"
out=$(bash "$U" 2>&1); echo "$out" | tail -1; echo "$out" | grep -q "UNDONE" && same && cron0 && ls "$R/root/finance/" | grep -q "xray_settle.py.undone_S1032_"; ok $? "undo: every file back, xray_settle.py kept aside, the crontab line out"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED" && cron1; ok $? "reinstall"
echo "# a later kit" >> "$R/root/finance/records.py"; out=$(bash "$U" 2>&1); echo "$out" | grep -q "a later change" && cron1; ok $? "undo refused after a later change (nothing undone)"
mk; echo "# drift" >> "$R/root/finance/records_drive.py"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "changed after this kit was built" && cron0 && [ ! -e "$R/root/finance/xray_settle.py" ]; ok $? "a wrong FROM refused, nothing placed"
mk; echo "# someone else's" > "$R/root/finance/xray_settle.py"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "is already there and is not this kit's" && cron0; ok $? "a strange xray_settle.py refused, nothing placed"
[ ! -e "$R/lock" ]; ok $? "the lock released"
rm -rf "$R"
echo "S1032 rehearsal $PASS/$((PASS+FAILN))"
[ "$FAILN" = 0 ]
