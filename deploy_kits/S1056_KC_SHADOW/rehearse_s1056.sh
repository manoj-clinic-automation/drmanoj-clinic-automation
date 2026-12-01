#!/bin/bash
# rehearse_s1056.sh -- kit S1056: the installer and undo on a MADE-UP root (never /root): dry run · a stop at [3/6] · a red at [4/6] and
# [5/6] (order_kc.py aside, the crontab as before) · install · again (ALREADY INSTALLED) · undo · reinstall over the kept-aside file ·
# a wrong order_rules.py refused · a strange order_kc.py refused · the lock released. The crontab is a file here.
# usage: bash rehearse_s1056.sh <live finance folder (*.py, spine/)> <finance.db copy> <spine.db copy> [PARTS]   (VPY = a python with flask)
# PARTS (default "abcd"): a = dry + stop at [3/6] · b = red at [4/6] and [5/6] · c = install, again, undo, reinstall · d = refusals
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"; LIVE="$1"; DBC="$2"; SPC="$3"; PARTS="${4:-abcd}"
has() { case "$PARTS" in *"$1"*) return 0;; esac; return 1; }
R=$(mktemp -d "${REH_BASE:-/tmp}/s1056_reh_XXXX"); PASS=0; FAILN=0
ok() { if [ "$1" = 0 ]; then PASS=$((PASS+1)); echo "PASS $2"; else FAILN=$((FAILN+1)); echo "FAIL $2"; fi; }
mk() { rm -rf "$R/root"; mkdir -p "$R/root/deploy" "$R/root/finance/spine"; \cp -p "$LIVE"/*.py "$R/root/finance/"; \cp -p "$LIVE"/spine/*.py "$R/root/finance/spine/" 2>/dev/null
       rm -f "$R/root/finance/order_kc.py"; cp "$DBC" "$R/root/finance/finance.db"; cp "$SPC" "$R/root/finance/spine/spine.db"
       printf '# m h dom mon dow command\n15 3 * * * /bin/true # an older line\n' > "$R/cron.txt"; }
printf '#!/bin/bash\nif [ "$1" = -l ]; then [ -f "$CRONF" ] && cat "$CRONF"; exit $?; fi\nif [ "$1" = - ]; then cat > "$CRONF"; exit 0; fi\nexit 2\n' > "$R/fcron"
chmod +x "$R/fcron"
export ROOT="$R/root" CRONTAB="$R/fcron" CRONF="$R/cron.txt" LOCK="$R/lock" TMPW="$R" VPY="${VPY:-python3}"
I="$KDIR/install_S1056_KC_SHADOW.sh"; U="$KDIR/undo_s1056.sh"
none() { [ ! -e "$R/root/finance/order_kc.py" ] && [ "$(grep -c S1056_KC_SHADOW "$R/cron.txt")" = 0 ] && grep -q "an older line" "$R/cron.txt"; }
one() { [ -e "$R/root/finance/order_kc.py" ] && [ "$(grep -c S1056_KC_SHADOW "$R/cron.txt")" = 1 ] && grep -q "an older line" "$R/cron.txt"; }
kcrows() { python3 -c "import sqlite3,sys; c=sqlite3.connect(sys.argv[1]); print(c.execute('SELECT COUNT(*) FROM order_kc_run').fetchone()[0])" "$R/root/finance/finance.db" 2>/dev/null || echo 0; }
has a && { mk; out=$(DRY=1 bash "$I" 2>&1); echo "$out" | tail -2; echo "$out" | grep -q "DRY RUN: every gate" && none && [ "$(kcrows)" = 0 ]; ok $? "dry run: green, nothing written (file, crontab, database)"; }
has a && { mk; out=$(REHEARSE_RED_AT=3 bash "$I" 2>&1); echo "$out" | grep -q "a forced stop before anything is placed" && none; ok $? "a stop at [3/6]: nothing placed"; }
has b && for at in 4 5; do mk; out=$(REHEARSE_RED_AT=$at bash "$I" 2>&1); echo "$out" | grep -q "RED after placing" && none && ls "$R/root/finance/" | grep -q "order_kc.py.red_S1056_"; ok $? "a red at [$at/6]: order_kc.py aside, the crontab as before"; done
if has c; then mk; out=$(bash "$I" 2>&1); echo "$out" | tail -3; echo "$out" | grep -q "INSTALLED" && one && [ "$(kcrows)" = 1 ]; ok $? "install: order_kc.py, the crontab line once, today's first K-C run"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "ALREADY INSTALLED" && one; ok $? "again: already installed, the crontab line still once"
out=$(bash "$U" 2>&1); echo "$out" | tail -1; echo "$out" | grep -q "UNDONE" && none && ls "$R/root/finance/" | grep -q "order_kc.py.undone_S1056_"; ok $? "undo: the crontab line out, order_kc.py kept aside"
out=$(bash "$I" 2>&1); echo "$out" | grep -q "INSTALLED" && one; ok $? "reinstall (the seed keeps its rows)"; fi
has d && { mk; echo "# drift" >> "$R/root/finance/order_rules.py"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "changed after this kit was built" && none; ok $? "a wrong order_rules.py refused, nothing placed"; }
has d && { mk; echo "# someone else's" > "$R/root/finance/order_kc.py"; out=$(bash "$I" 2>&1); echo "$out" | grep -q "is already there and is not this kit's" && [ "$(grep -c S1056_KC_SHADOW "$R/cron.txt")" = 0 ]; ok $? "a strange order_kc.py refused, nothing placed"; }
[ ! -e "$R/lock" ]; ok $? "the lock released"
rm -rf "$R"
echo "S1056 rehearsal ($PARTS) $PASS/$((PASS+FAILN))"
[ "$FAILN" = 0 ]
