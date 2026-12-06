#!/bin/bash
# undo_s1104.sh · kit S1104_NAMES_LEARNER -- the two crontab lines out; names_learn.py set aside as names_learn.py.undone_S1104.
# What its passes compared and learnt stays (the same rows his Sarvam page writes); the heartbeat setting stays. Refused when the
# file has changed since.
set -u
KIT="S1104_NAMES_LEARNER"; TAG="# S1104_NAMES_LEARNER"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; CRONTAB="${CRONTAB:-crontab}"; NB="$ROOT/finance/names_learn.py"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
TO="$(awk '$2=="finance/names_learn.py"{print $1}' "$KDIR/TO_PINS.md5")"
if [ ! -f "$NB" ] && [ "$("$CRONTAB" -l 2>/dev/null | grep -c -F -- "$TAG")" = 0 ]; then echo "$KIT: nothing to undo"; exit 0; fi
[ "$(m5 "$NB")" = "$TO" ] || { echo "!! $NB is not S1104's -- a later change. STOP, nothing undone. Tell Claude."; exit 1; }
T=$(mktemp); "$CRONTAB" -l > "$T" 2>/dev/null && [ -s "$T" ] || { echo "!! the crontab could not be read - nothing undone."; rm -f "$T"; exit 1; }
grep -v -F -- "$TAG" "$T" > "$T.want"; "$CRONTAB" - < "$T.want" || { echo "!! the crontab could not be written - nothing undone."; exit 1; }
mv -f "$NB" "$NB.undone_S1104"; rm -f "$T" "$T.want"
echo "   crontab $TAG lines: $("$CRONTAB" -l 2>/dev/null | grep -c -F -- "$TAG") · names_learn.py $( [ -f "$NB" ] && echo 'STILL THERE' || echo 'set aside')"
echo "$KIT: UNDONE"
