#!/bin/bash
# rehearse_s1104.sh -- kit S1104 on a MADE-UP root (never /root), a made-up crontab, a made-up assets.db: dry run . red at [4/6] .
# red at [5/6] . install . again . undo . reinstall . undo refused after a later change . a changed purchase_app.py refused.
#   usage: bash rehearse_s1104.sh <FROM finance dir> <finance.db copy> <assets.db (made-up)>
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; APPF="$1"; DBC="$2"; ADB="$3"
R=$(mktemp -d "${HOME}/s1104_reh_XXXX"); PASS=0; FAILN=0
ok() { if [ "$1" = 0 ]; then PASS=$((PASS+1)); echo "PASS $2"; else FAILN=$((FAILN+1)); echo "FAIL $2"; fi; }
mk() { rm -rf "$R/root"; mkdir -p "$R/root/finance" "$R/root/deploy" "$R/root/shared" "$R/root/assetapp"; cp -r "$APPF"/. "$R/root/finance/"; rm -f "$R/root/finance/names_learn.py"*
  cp "$DBC" "$R/root/finance/finance.db"; cp "$ADB" "$R/root/assetapp/assets.db"; printf '# m h dom mon dow command\n17 * * * * true # SOME_OTHER_JOB\n' > "$R/cron.txt"; }
printf '#!/bin/bash\nif [ "$1" = "-l" ]; then cat "$CRONF"; elif [ "$1" = "-" ]; then cat > "$CRONF"; fi\n' > "$R/fcron"; chmod +x "$R/fcron"
export ROOT="$R/root" CRONTAB="$R/fcron" CRONF="$R/cron.txt" LOCK="$R/lock" TMPW="$R" APY="${APY:-python3}" VPY="${VPY:-python3}"
I="$KDIR/install_S1104_NAMES_LEARNER.sh"; U="$KDIR/undo_s1104.sh"
same() { [ ! -e "$R/root/finance/names_learn.py" ] && ! grep -q S1104 "$R/cron.txt" && grep -q SOME_OTHER_JOB "$R/cron.txt"; }
mk; out=$(DRY=1 bash "$I" 2>&1); echo "$out" | grep "\[3/6\]" | cut -c1-200; echo "$out" | grep -q "DRY RUN: every gate" && same; ok $? "dry run: green, nothing written"
mk; out=$(REHEARSE_RED_AT=4 bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same; ok $? "a red at [4/6]: everything put back"
mk; out=$(REHEARSE_RED_AT=5 bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && same; ok $? "a red at [5/6]: everything put back"
mk; out=$(bash "$I" 2>&1); echo "$out" | grep -E "\[5/6\]|\[6/6\]" | cut -c1-200; echo "$out" | grep -q "INSTALLED" && ! same && [ "$(grep -c S1104_NAMES_LEARNER "$R/cron.txt")" = 2 ] && grep -q SOME_OTHER_JOB "$R/cron.txt"; ok $? "install (one file + two crontab lines; the other line kept)"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "ALREADY INSTALLED"; ok $? "again: already installed"
out=$(bash "$U" 2>&1); echo "$out" | tail -1; echo "$out" | grep -q "UNDONE" && same; ok $? "undo: file set aside, crontab lines out"
mk; out=$(bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED"; ok $? "reinstall"
echo "# a later kit" >> "$R/root/finance/names_learn.py"; out=$(bash "$U" 2>&1); echo "$out" | grep -q "a later change"; ok $? "undo refused after a later change"
mk; echo "# drift" >> "$R/root/finance/purchase_app.py"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "changed after this kit was built" && same; ok $? "a changed purchase_app.py refused, nothing placed"
rm -rf "$R"
echo "S1104 rehearsal $PASS/$((PASS+FAILN))"
