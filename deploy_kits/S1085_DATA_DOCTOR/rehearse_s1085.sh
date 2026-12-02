#!/bin/bash
# rehearse_s1085.sh -- kit S1085 on a MADE-UP root (never /root) and a fake crontab: dry run . red at [4/6] . red at [5/6] . install . again .
# undo . reinstall . undo refused after a later change . a file already there refused.   usage: bash rehearse_s1085.sh <finance dir> <db copy>
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; APPF="$1"; DBC="$2"
R=$(mktemp -d /tmp/s1085_reh_XXXX); PASS=0; FAILN=0
ok() { if [ "$1" = 0 ]; then PASS=$((PASS+1)); echo "PASS $2"; else FAILN=$((FAILN+1)); echo "FAIL $2"; fi; }
mk() { rm -rf "$R/root"; mkdir -p "$R/root/finance" "$R/root/deploy" "$R/root/shared"; cp -r "$APPF"/. "$R/root/finance/"; rm -f "$R/root/finance/data_doctor.py"
  cp "$DBC" "$R/root/finance/finance.db"; printf '0 1 * * * true # other line\n' > "$R/cron.txt"; }
printf '#!/bin/bash\nif [ "${1:-}" = "-l" ]; then cat "$CRONF"; elif [ "${1:-}" = "-" ]; then cat > "$CRONF"; fi\n' > "$R/fcron"; chmod +x "$R/fcron"
export ROOT="$R/root" CRONTAB="$R/fcron" CRONF="$R/cron.txt" LOCK="$R/lock" TMPW="$R" APY="${APY:-python3}" VPY="${VPY:-python3}"
I="$KDIR/install_S1085_DATA_DOCTOR.sh"; U="$KDIR/undo_s1085.sh"
clean() { [ ! -e "$R/root/finance/data_doctor.py" ] && ! grep -q S1085 "$R/cron.txt" && grep -q "other line" "$R/cron.txt"; }
mk; out=$(DRY=1 bash "$I" 2>&1); echo "$out" | grep "\[3/6\]" | cut -c1-160; echo "$out" | grep -q "DRY RUN: every gate" && clean; ok $? "dry run: green, nothing written"
mk; out=$(REHEARSE_RED_AT=4 bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && clean; ok $? "a red at [4/6]: file out, crontab back"
mk; out=$(REHEARSE_RED_AT=5 bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && clean; ok $? "a red at [5/6]: file out, crontab back"
mk; out=$(bash "$I" 2>&1); echo "$out" | grep -E "\[5/6\]|\[6/6\]" | cut -c1-200; echo "$out" | grep -q "INSTALLED" && [ -f "$R/root/finance/data_doctor.py" ] && [ "$(grep -c S1085 "$R/cron.txt")" = 1 ]; ok $? "install (file + one crontab line)"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "ALREADY INSTALLED"; ok $? "again: already installed"
out=$(bash "$U" 2>&1); echo "$out" | tail -1; echo "$out" | grep -q "UNDONE" && ! grep -q S1085 "$R/cron.txt" && [ -f "$R/root/finance/data_doctor.py.undone_S1085" ]; ok $? "undo: line out, file set aside"
mk; out=$(bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED"; ok $? "reinstall"
echo "# a later kit" >> "$R/root/finance/data_doctor.py"; out=$(bash "$U" 2>&1); echo "$out" | grep -q "a later change"; ok $? "undo refused after a later change"
mk; echo "# someone's" > "$R/root/finance/data_doctor.py"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "already there"; ok $? "a file already there refused, nothing placed"
rm -rf "$R"
echo "S1085 rehearsal $PASS/$((PASS+FAILN))"
