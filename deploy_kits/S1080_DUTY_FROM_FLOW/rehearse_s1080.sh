#!/bin/bash
# rehearse_s1080.sh -- kit S1080: the installer and undo on a MADE-UP root (never /root): dry run . red at [4/6] . red at [5/6] . install .
# again . undo . reinstall . undo refused after a later change . a wrong FROM refused . a map not v29 refused.
# usage: bash rehearse_s1080.sh <FROM finance dir> <finance.db copy> <DUTY_MAP v29>
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; APPF="$1"; DBC="$2"; DMC="$3"
R=$(mktemp -d /tmp/s1080_reh_XXXX); PASS=0; FAILN=0
ok() { if [ "$1" = 0 ]; then PASS=$((PASS+1)); echo "PASS $2"; else FAILN=$((FAILN+1)); echo "FAIL $2"; fi; }
mk() { rm -rf "$R/root"; mkdir -p "$R/root/finance/logs" "$R/root/deploy" "$R/root/shared" "$R/root/finance/_off"
  cp -r "$APPF"/. "$R/root/finance/"; rm -f "$R/root/finance/order_flow_due.py"; cp "$DBC" "$R/root/finance/finance.db"
  printf 'MAILTO=""\n0 3 * * * true # A\n7,37 * * * * true # B\n' > "$R/cron.txt"; }
printf '#!/bin/bash\necho "$@" >> "$SYSLOG"; exit 0\n' > "$R/fsys"; printf '#!/bin/bash\necho 200\n' > "$R/fhz"; printf '#!/bin/bash\necho 302\n' > "$R/fdoor"; printf '#!/bin/bash\ntrue\n' > "$R/flog"
printf '#!/bin/bash\nif [ "$1" = "-l" ]; then cat "$CRONF"; else cat > "$CRONF"; fi\n' > "$R/fcron"
chmod +x "$R"/f*
export ROOT="$R/root" SYSTEMCTL="$R/fsys" SYSLOG="$R/sys.log" HEALTH_CMD="$R/fhz" DOOR_CMD="$R/fdoor" LOG_CMD="$R/flog" DMAP="$DMC"
export LOCK="$R/lock" NAP=0 TMPW="$R" APY="${APY:-python3}" VPY="${VPY:-python3}" CRONTAB="$R/fcron" CRONF="$R/cron.txt"
I="$KDIR/install_S1080_DUTY_FROM_FLOW.sh"; U="$KDIR/undo_s1080.sh"
same() { cmp -s "$APPF/aaj_seed.py" "$R/root/finance/aaj_seed.py" && [ ! -e "$R/root/finance/order_flow_due.py" ] && ! grep -q S1080 "$R/cron.txt"; }
mk; out=$(DRY=1 bash "$I" 2>&1); echo "$out" | grep "\[3/6\]" | cut -c1-200; echo "$out" | grep -q "DRY RUN: every gate" && same; ok $? "dry run: green, nothing written"
mk; out=$(REHEARSE_RED_AT=4 bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same; ok $? "a red at [4/6]: everything put back"
mk; out=$(REHEARSE_RED_AT=5 bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same && [ "$(wc -l < "$R/cron.txt")" = 3 ]; ok $? "a red at [5/6]: everything put back, the crontab as it was"
mk; out=$(bash "$I" 2>&1); echo "$out" | tail -3 | cut -c1-220; echo "$out" | grep -q "INSTALLED" && ! same && [ "$(grep -c S1080 "$R/cron.txt")" = 1 ] && [ "$(wc -l < "$R/cron.txt")" = 4 ]; ok $? "install (two files, one cron line, nothing else lost)"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "ALREADY INSTALLED"; ok $? "again: already installed"
out=$(bash "$U" 2>&1); echo "$out" | tail -1 | cut -c1-160; echo "$out" | grep -q "UNDONE" && same && [ "$(wc -l < "$R/cron.txt")" = 3 ]; ok $? "undo: aaj_seed back, the cron line out, order_flow_due.py aside"
mk; out=$(bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED"; ok $? "reinstall"
echo "# a later kit" >> "$R/root/finance/aaj_seed.py"; out=$(bash "$U" 2>&1); echo "$out" | grep -q "a later change"; ok $? "undo refused after a later change"
mk; echo "# drift" >> "$R/root/finance/aaj_seed.py"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "changed after this kit was built"; ok $? "a wrong FROM refused, nothing placed"
mk; out=$(DMAP="$KDIR/DUTY_MAP_v28.json" bash "$I" 2>&1); echo "$out" | grep -q "not v29" && same; ok $? "a map not v29 refused, nothing placed"
rm -rf "$R"
echo "S1080 rehearsal $PASS/$((PASS+FAILN))"
