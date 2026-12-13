#!/bin/bash
# undo_s1270.sh · kit S1270_DUE_DOOR -- /root/assetapp/due_door.py taken out (moved aside as due_door.py.off_S1270_<stamp>);
# nothing else changes, nothing is restarted. Refused when the file there is not this kit's. A reader of the door then reports
# its source as not answering (fail-soft), as before it existed.
set -u
KIT="S1270_DUE_DOOR"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
NEWF=("assetapp/due_door.py")
STAMP="$(date +%Y%m%d_%H%M%S)"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
mkdir "$LOCK" 2>/dev/null || { echo "!! another build holds the lock $LOCK - nothing undone. Run it again in five minutes."; exit 3; }
echo "$KIT undo $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; trap 'rm -f "$LOCK/owner"; rmdir "$LOCK" 2>/dev/null' EXIT
for n in "${NEWF[@]}"; do cur=$(m5 "$ROOT/$n")
  [ -n "$cur" ] || { echo "$KIT: nothing to undo - $ROOT/$n is not there."; exit 0; }
  [ "$cur" = "$(to_of "$n")" ] || { echo "!! $ROOT/$n is $(echo "$cur" | cut -c1-8), not S1270's -- a later change. STOP, nothing undone. Tell Claude."; exit 1; }; done
for n in "${NEWF[@]}"; do mv -f "$ROOT/$n" "$ROOT/$n.off_S1270_$STAMP" || { echo "!! could not take out $n - send a photo of this screen to Claude."; exit 1; }
  echo "   $n $([ -f "$ROOT/$n" ] && echo 'STILL THERE' || echo 'taken out')"; done
echo "$KIT: UNDONE (nothing restarted)"
