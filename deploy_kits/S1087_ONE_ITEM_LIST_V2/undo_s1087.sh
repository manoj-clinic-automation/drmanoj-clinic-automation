#!/bin/bash
# undo_s1087.sh · kit S1087_ONE_ITEM_LIST_V2 -- the joins taken back (rows kept, marked undone), spine_build.py and data_doctor.py back from
# their .bak_S1087_* copies, item_name.py set aside as item_name.py.undone_S1087, the # S331_SPINE line back as it was. The next 10-minute
# spine run then builds as before. Refused when any file has changed since this kit.
set -u
KIT="S1087_ONE_ITEM_LIST_V2"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; CRONTAB="${CRONTAB:-crontab}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
pin() { awk -v f="$2" '$2==f{print $1}' "$KDIR/$1"; }
CRON_OLD="$(cat "$KDIR/cron_old.txt")"; CRON_NEW="$(cat "$KDIR/cron_new.txt")"
for f in finance/item_name.py finance/spine/spine_build.py finance/data_doctor.py; do
  [ "$(m5 "$ROOT/$f")" = "$(pin TO_PINS.md5 "$f")" ] || { echo "!! $ROOT/$f is not S1087's -- a later change. STOP, nothing undone. Tell Claude."; exit 1; }; done
for f in finance/spine/spine_build.py finance/data_doctor.py; do FROM="$(pin FROM_PINS.md5 "$f")"
  [ "$(m5 "$ROOT/$f.bak_S1087_${FROM:0:8}")" = "$FROM" ] || { echo "!! the copy $f.bak_S1087_${FROM:0:8} is missing - STOP, nothing undone. Tell Claude."; exit 1; }; done
T=$(mktemp); "$CRONTAB" -l > "$T" 2>/dev/null && [ -s "$T" ] || { echo "!! the crontab could not be read - nothing undone."; rm -f "$T"; exit 1; }
U=$(cd "$ROOT/finance" && "$VPY" -W ignore -B item_name.py undo all 2>&1 | tail -1); echo "   $U"
awk -v o="$CRON_OLD" -v n="$CRON_NEW" '$0==n{print o; next}{print}' "$T" > "$T.want"; "$CRONTAB" - < "$T.want" || { echo "!! the crontab could not be written - files left as they are."; exit 1; }
for f in finance/spine/spine_build.py finance/data_doctor.py; do FROM="$(pin FROM_PINS.md5 "$f")"; \cp -p "$ROOT/$f.bak_S1087_${FROM:0:8}" "$ROOT/$f"; done
mv -f "$ROOT/finance/item_name.py" "$ROOT/finance/item_name.py.undone_S1087"; rm -f "$T" "$T.want"
echo "   crontab: old line $("$CRONTAB" -l 2>/dev/null | grep -c -x -F -- "$CRON_OLD") . new line $("$CRONTAB" -l 2>/dev/null | grep -c -x -F -- "$CRON_NEW")"
echo "   spine_build.py $(m5 "$ROOT/finance/spine/spine_build.py" | cut -c1-8) . data_doctor.py $(m5 "$ROOT/finance/data_doctor.py" | cut -c1-8) . item_name.py $( [ -f "$ROOT/finance/item_name.py" ] && echo 'STILL THERE' || echo 'set aside')"
echo "$KIT: UNDONE"
