#!/bin/bash
# rehearse_s1025.sh -- kit S1025: the installer and undo on a MADE-UP root (never /root): dry run · red at [4/6] · red at [5/6] · red at
# [6/6] (after the crontab line) · install · again (ALREADY INSTALLED) · undo · reinstall · undo refused after a later change · a wrong
# FROM refused · a strange xray_match.py refused · a tampered kit xray_match.py refused at [0/6] · the lock released. The crontab is a file here (a stand-in crontab command).
# usage: bash rehearse_s1025.sh <live tree: finance/*.py at FROM> <finance.db copy> <repo dir holding deploy_kits/S1022.., S1023.., S1002..>
#        REH_BASE=<folder for the made-up root> (default /tmp)
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; LIVE="$1"; DBC="$2"; RP="$3"
R=$(mktemp -d "${REH_BASE:-/tmp}/s1025_reh_XXXX"); PASS=0; FAILN=0
ok() { if [ "$1" = 0 ]; then PASS=$((PASS+1)); echo "PASS $2"; else FAILN=$((FAILN+1)); echo "FAIL $2"; fi; }
mk() { rm -rf "$R/root"; mkdir -p "$R/root/deploy" "$R/root/finance"; \cp -p "$LIVE"/finance/*.py "$LIVE"/finance/freshness_legs.json "$R/root/finance/"; cp "$DBC" "$R/root/finance/finance.db"
       printf '# m h dom mon dow command\n15 3 * * * /bin/true # an older line\n' > "$R/cron.txt"; }
printf '#!/bin/bash\necho "$@" >> "$SYSLOG"; exit 0\n' > "$R/fsys"
printf '#!/bin/bash\n[ "$2" = /finance/healthz ] && echo 200 || echo 302\n' > "$R/fhz"
printf '#!/bin/bash\necho 302\n' > "$R/fdoor"; printf '#!/bin/bash\ntrue\n' > "$R/flog"
printf '#!/bin/bash\nif [ "$1" = -l ]; then [ -f "$CRONF" ] && cat "$CRONF"; exit $?; fi\nif [ "$1" = - ]; then cat > "$CRONF"; exit 0; fi\nexit 2\n' > "$R/fcron"
chmod +x "$R"/f*
export ROOT="$R/root" SYSTEMCTL="$R/fsys" SYSLOG="$R/sys.log" HEALTH_CMD="$R/fhz" DOOR_CMD="$R/fdoor" LOG_CMD="$R/flog" REPO="$RP"
export CRONTAB="$R/fcron" CRONF="$R/cron.txt" LOCK="$R/lock" NAP=0 TMPW="$R" VPY="${VPY:-python3}"
I="$KDIR/install_S1025_XRAY_TRUTH.sh"; U="$KDIR/undo_s1025.sh"
FL="finance/records.py finance/check_screens.py finance/slip_log.py finance/clinic_lists.py finance/xray_photo_nudge.py finance/xray_noslip.py finance/freshness_legs.json"
same() { for f in $FL; do cmp -s "$LIVE/$f" "$R/root/$f" || return 1; done; [ ! -e "$R/root/finance/xray_match.py" ]; }
cron0() { [ "$(grep -c S1025_XRAY_MATCH "$R/cron.txt")" = 0 ] && grep -q "an older line" "$R/cron.txt"; }
cron1() { [ "$(grep -c S1025_XRAY_MATCH "$R/cron.txt")" = 1 ] && grep -q "an older line" "$R/cron.txt"; }
tbl() { "$VPY" -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); print(c.execute(\"SELECT COUNT(*) FROM sqlite_master WHERE name='xray_day_state'\").fetchone()[0])" "$R/root/finance/finance.db"; }
mk; out=$(DRY=1 bash "$I" 2>&1); echo "$out" | tail -2; echo "$out" | grep -q "DRY RUN: every gate" && same && cron0 && [ "$(tbl)" = 0 ]; ok $? "dry run: green, nothing written (files, crontab, database)"
for at in 4 5 6; do mk; out=$(REHEARSE_RED_AT=$at bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same && cron0 && [ "$(tbl)" = 1 ]; ok $? "a red at [$at/6]: every file, xray_match.py and the crontab put back; the empty table kept"; done
mk; out=$(bash "$I" 2>&1); echo "$out" | tail -3; echo "$out" | grep -q "INSTALLED" && ! same && cron1 && [ "$(tbl)" = 1 ]; ok $? "install: the files, the crontab line once, the table written"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "ALREADY INSTALLED" && cron1; ok $? "again: already installed, the crontab line still once"
out=$(bash "$U" 2>&1); echo "$out" | tail -1; echo "$out" | grep -q "UNDONE" && same && cron0 && ls "$R/root/finance/" | grep -q "xray_match.py.undone_S1025_" && [ "$(tbl)" = 1 ]; ok $? "undo: every file back (the legs file too), xray_match.py kept aside, the crontab line out, the table kept"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED" && cron1; ok $? "reinstall"
echo "# a later kit" >> "$R/root/finance/records.py"; out=$(bash "$U" 2>&1); echo "$out" | grep -q "a later change" && cron1; ok $? "undo refused after a later change (nothing undone)"
mk; echo "# drift" >> "$R/root/finance/slip_log.py"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "changed after this kit was built" && cron0 && [ ! -e "$R/root/finance/xray_match.py" ] && [ "$(tbl)" = 1 ]; ok $? "a wrong FROM refused, nothing placed but the empty table (the first step)"
mk; echo "# someone else's" > "$R/root/finance/xray_match.py"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "is already there and is not this kit's" && cron0; ok $? "a strange xray_match.py refused, nothing placed"
mk; \cp -rp "$KDIR" "$R/kitx"; echo "# tampered" >> "$R/kitx/xray_match.py"; out=$(bash "$R/kitx/install_S1025_XRAY_TRUTH.sh" 2>&1); rm -rf "$R/kitx"
echo "$out" | grep -q "\[0/6\] the kit's xray_match.py is not at its TO pin" && same && cron0 && [ "$(tbl)" = 0 ]; ok $? "a kit whose xray_match.py is not at its pin: refused at [0/6], nothing run on the database"
[ ! -e "$R/lock" ]; ok $? "the lock released"
rm -rf "$R"
echo "S1025 rehearsal $PASS/$((PASS+FAILN))"
[ "$FAILN" = 0 ]
