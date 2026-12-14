#!/bin/bash
# undo_s1308.sh -- puts S1308 . S1309 . S1310 back: lab_journey.py (b927a5bf) and lab_collect.py (b9d19d70) from their
# backups; the reader's cron line back to every 15 minutes; clinic-finance restarted. No data is written by the kit.
set -u
FIN="${FIN:-/root/finance}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"; CRON_CMD="${CRON_CMD:-crontab}"
KDIR="$(cd "$(dirname "$0")" && pwd)"; FPY="${FPY:-/usr/bin/python3}"
for f in lab_journey.py:b927a5bf lab_collect.py:b9d19d70; do n=${f%%:*}; p=${f##*:}; B="$FIN/$n.bak_S1308_$p"
  if [ -f "$B" ]; then cp -p "$B" "$FIN/$n" && echo "$n put back ($(md5sum "$FIN/$n" | cut -c1-8))"; else echo "!! no backup $B -- $n left as it is"; fi; done
T=$(mktemp); $CRON_CMD -l 2>/dev/null | "$FPY" "$KDIR/cron_s1308.py" undo > "$T"; rc=$?
if [ $rc = 0 ]; then $CRON_CMD "$T" && echo "the reader's cron line put back (every 15 minutes)"; elif [ $rc = 3 ]; then echo "the reader's cron line already as before"; else echo "!! the reader's cron line not recognised -- left as it is"; fi
rm -f "$T"
"$SYSTEMCTL" restart "$SVC" && echo "$SVC restarted"
