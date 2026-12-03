#!/bin/bash
# rehearse_s1087.sh -- kit S1087 on a MADE-UP root (never /root) and a fake crontab: dry run . red at [4/6] . red at [5/6] . install . again .
# undo . reinstall . undo refused after a later change . a wrong FROM refused.
# usage: bash rehearse_s1087.sh <live-shaped finance dir (with spine/)> <db copy> <readings dir> [<a spine.db copy>]
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; APPF="$1"; DBC="$2"; RDG="$3"; SPC="${4:-}"
R=$(mktemp -d /tmp/s1087_reh_XXXX); PASS=0; FAILN=0
ok() { if [ "$1" = 0 ]; then PASS=$((PASS+1)); echo "PASS $2"; else FAILN=$((FAILN+1)); echo "FAIL $2"; fi; }
OLDL="$(cat "$KDIR/cron_old.txt")"
mk() { rm -rf "$R/root"; mkdir -p "$R/root/finance" "$R/root/deploy" "$R/root/shared"; cp -r "$APPF"/. "$R/root/finance/"; rm -f "$R/root/finance/item_name.py"
  cp "$DBC" "$R/root/finance/finance.db"; [ -n "$SPC" ] && cp "$SPC" "$R/root/finance/spine/spine.db"; printf '0 1 * * * true # other line\n%s\n55 23 * * * true # S331_SPINE compare\n' "$OLDL" > "$R/cron.txt"; }
printf '#!/bin/bash\nif [ "${1:-}" = "-l" ]; then cat "$CRONF"; elif [ "${1:-}" = "-" ]; then cat > "$CRONF"; fi\n' > "$R/fcron"; chmod +x "$R/fcron"
export ROOT="$R/root" CRONTAB="$R/fcron" CRONF="$R/cron.txt" LOCK="$R/lock" TMPW="$R" APY="${APY:-python3}" VPY="${VPY:-python3}" READINGS="$RDG"
I="$KDIR/install_S1087_ONE_ITEM_LIST_V2.sh"; U="$KDIR/undo_s1087.sh"
F0=$(md5sum "$APPF/spine/spine_build.py" | cut -c1-32); D0=$(md5sum "$APPF/data_doctor.py" | cut -c1-32)
clean() { [ ! -e "$R/root/finance/item_name.py" ] && grep -q -x -F -- "$OLDL" "$R/cron.txt" && [ "$(wc -l < "$R/cron.txt")" = 3 ] &&
  [ "$(md5sum "$R/root/finance/spine/spine_build.py" | cut -c1-32)" = "$F0" ] && [ "$(md5sum "$R/root/finance/data_doctor.py" | cut -c1-32)" = "$D0" ]; }
mk; out=$(DRY=1 bash "$I" 2>&1); echo "$out" | grep "\[3/6\]" | cut -c1-200; echo "$out" | grep -q "DRY RUN: every gate" && clean; ok $? "dry run: green, nothing written"
mk; out=$(REHEARSE_RED_AT=4 bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && clean; ok $? "a red at [4/6]: files back, crontab back"
mk; out=$(REHEARSE_RED_AT=5 bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && clean; ok $? "a red at [5/6]: files back, crontab back"
mk; out=$(bash "$I" 2>&1); echo "$out" | grep -E "\[5/6\]|\[6/6\]" | cut -c1-200; echo "$out" | grep -q "INSTALLED" && [ -f "$R/root/finance/item_name.py" ] && grep -q "S331_SPINE S1087" "$R/cron.txt" && [ "$(wc -l < "$R/cron.txt")" = 3 ]; ok $? "install (3 files + the one line replaced, line count kept)"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "ALREADY INSTALLED"; ok $? "again: already installed"
out=$(bash "$U" 2>&1); echo "$out" | tail -1; echo "$out" | grep -q "UNDONE" && [ -f "$R/root/finance/item_name.py.undone_S1087" ] && rm -f "$R/root/finance/item_name.py.undone_S1087" && clean; ok $? "undo: line back, files back, item_name set aside"
mk; out=$(bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED"; ok $? "reinstall"
echo "# a later kit" >> "$R/root/finance/data_doctor.py"; out=$(bash "$U" 2>&1); echo "$out" | grep -q "a later change"; ok $? "undo refused after a later change"
mk; echo "# someone's" >> "$R/root/finance/spine/spine_build.py"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "not e981723d\|STOP, nothing installed" && [ ! -e "$R/root/finance/item_name.py" ]; ok $? "a spine_build.py not at its FROM pin refused, nothing placed"
rm -rf "$R"
echo "S1087 rehearsal $PASS/$((PASS+FAILN))"
