#!/bin/bash
# rehearse_s1245.sh -- kit S1245 on a MADE-UP root (never /root), step by step (REH_DIR keeps one root between calls):
#   1 dry run with the REAL walk and control · r a red at [4/6] and at [5/6] (all five put back) · 2i install · 2a again · 2u --undo ·
#   2r reinstall · 2x --undo refused after a later change · 3f a wrong FROM refused · 3s staff_jobs.py not at S1244's pin refused ·
#   3n a NEW server traceback stops it (put back)
# After step 1 the walk's verdict is stood in (WALK_CMD) so each step tests the installer's own gates, backups, swaps and undo.
# usage: bash rehearse_s1245.sh <tree: portal/ wa/ finance/ (today's files)> <staff_jobs.py at S1244> <a COPY of finance.db> [step]
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; TREE="$1"; SJF="$2"; FDBC="$3"; PART="${4:-all}"
part() { [ "$PART" = all ] || [ "$PART" = "$1" ] || [ "$PART" = "${1:0:1}" ]; }
if [ -n "${REH_DIR:-}" ]; then R="$REH_DIR"; mkdir -p "$R"; else R=$(mktemp -d "${REH_TMP:-/tmp}/s1245_reh_XXXX"); fi; PASS=0; FAILN=0
ok() { if [ "$1" = 0 ]; then PASS=$((PASS+1)); echo "PASS $2"; else FAILN=$((FAILN+1)); echo "FAIL $2"; fi; }
FILES="portal/portal.py portal/tile_grants.json finance/aaj_duties.json finance/aaj_seed.py finance/owner_console.py"
mk() { rm -rf "$R/root"; mkdir -p "$R/root/deploy" "$R/root/assetapp"; cp -r "$TREE/portal" "$TREE/wa" "$TREE/finance" "$R/root/"
  cp "$SJF" "$R/root/assetapp/staff_jobs.py"; cp "$FDBC" "$R/root/finance/finance.db"; }
printf '#!/bin/bash\necho "$@" >> "$SYSLOG"; exit 0\n' > "$R/fsys"; printf '#!/bin/bash\necho 200\n' > "$R/fhz"; printf '#!/bin/bash\ntrue\n' > "$R/flog"
printf '#!/bin/bash\nif [ "$1" = new ]; then echo "S1245 walk 22/22"; else echo "CONTROL: 12 of 22 went red as they must"; fi\n' > "$R/fwalk"; chmod +x "$R"/f*
export ROOT="$R/root" SYSTEMCTL="$R/fsys" SYSLOG="$R/sys.log" HEALTH_CMD="$R/fhz" LOG_CMD="$R/flog" LOCK="$R/lock" NAP=0 TMPROOT="$R" VPY="${VPY:-$(command -v python3)}"
I="$KDIR/install_S1245_STAFF_JOBS_LINES.sh"
same() { for f in $FILES; do cmp -s "$TREE/$f" "$R/root/$f" || return 1; done; }
allnew() { for f in $FILES; do cmp -s "$KDIR/to/$f" "$R/root/$f" || return 1; done; }
part 1 && { mk; out=$(DRY=1 bash "$I" 2>&1); echo "$out" | tail -4; echo "$out" | grep -q "DRY ok" && same; ok $? "dry run with the REAL walk and control: green, nothing written"; }
export WALK_CMD="$R/fwalk"
part r && { for at in 4 5; do mk; out=$(FORCE_RED_AT=$at bash "$I" 2>&1); echo "$out" | grep -q "RED (" && same; ok $? "a red at [$at/6]: all five put back"; done; }
part 2i && { mk; out=$(bash "$I" 2>&1); echo "$out" | tail -5; echo "$out" | grep -q "INSTALLED" && allnew && [ "$(ls "$R/root"/portal/*.bak_S1245_* "$R/root"/finance/*.bak_S1245_* | wc -l)" = 5 ]
  ok $? "install: five placed and read back, five backups"; }
part 2a && { out=$(bash "$I" 2>&1); echo "$out" | grep -q "ALREADY in place"; ok $? "again: already in place"; }
part 2u && { out=$(bash "$I" --undo 2>&1); echo "$out" | tail -2; echo "$out" | grep -q "UNDONE" && same; ok $? "--undo: all five back"; }
part 2r && { out=$(bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED" && allnew; ok $? "reinstall: placed"; }
part 2x && { echo "# a later kit" >> "$R/root/finance/owner_console.py"; out=$(bash "$I" --undo 2>&1); echo "$out" | grep -q "a later change"; ok $? "--undo refused after a later change"; }
part 3f && { mk; echo "# drift" >> "$R/root/finance/aaj_seed.py"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "changed after this kit was built" && ! ls "$R/root"/finance/*.bak_S1245_* >/dev/null 2>&1
  ok $? "a wrong FROM refused, nothing placed"; }
part 3s && { mk; echo "# not S1244" >> "$R/root/assetapp/staff_jobs.py"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "install S1244 first"; ok $? "staff_jobs.py not at S1244's pin: refused"; }
part 3n && { printf '#!/bin/bash\necho "gunicorn[2]: [INFO] Starting gunicorn 23.0.0"\necho "gunicorn[3]: Traceback (most recent call last):"\n' > "$R/flog_new"; chmod +x "$R/flog_new"
  mk; out=$(LOG_CMD="$R/flog_new" bash "$I" 2>&1); echo "$out" | grep -q "RED (" && same; ok $? "a NEW server traceback stops it: all five put back"; }
[ -n "${REH_DIR:-}" ] || rm -rf "$R"
echo "S1245 rehearsal $PASS/$((PASS+FAILN))"
