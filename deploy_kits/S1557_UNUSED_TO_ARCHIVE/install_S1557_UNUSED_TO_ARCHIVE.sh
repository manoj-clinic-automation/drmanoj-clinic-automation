#!/bin/bash
# install_S1557_UNUSED_TO_ARCHIVE.sh -- S1557 (the parent, S758, 23-Dec-2026; clean-up step p11, his 'Ok, and p11?' 06:40):
#   35 .py files that nothing names (old portal copies, one-time patchers, probes, one-time jobs, the stray
#   /root/wa/staff_ledger.py v3.1) are MOVED, not deleted, to /root/_archive/S1557/ under their own folder names.
#   Nothing running uses them, so nothing is restarted. Five hand/restore tools stay where they are.
#   [1/5] kit sums  [2/5] the ground (each file at its md5)  [3/5] the box re-checked: nothing names them
#   [4/5] moved and read back  [5/5] health, the plan card's step p11 marked done.
#   DRY=1: [1]-[3].   Undo: bash /root/deploy/repo/deploy_kits/S1557_UNUSED_TO_ARCHIVE/install_S1557_UNUSED_TO_ARCHIVE.sh --undo
set -u
KIT="S1557_UNUSED_TO_ARCHIVE"; KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; ARC="${ARC:-$ROOT/_archive/S1557}"; ETC="${ETC:-/etc}"; ULB="${ULB:-/usr/local/bin}"
SPY="${SPY:-/root/wa/venv/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
RPORT="${RPORT:-8099}"; FPORT="${FPORT:-8106}"
CRON_CMD="${CRON_CMD:-crontab -l}"; PS_CMD="${PS_CMD:-ps -eo args}"
PLAN_CMD="${PLAN_CMD:-/root/wa/venv/bin/python3 /root/finance/cleanup_plan.py --done p11 --kit $KIT}"
SCR="$(mktemp -d "${TMPROOT:-/tmp}/s1557_inst.XXXXXX")"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0
say() { echo "$@"; }
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $2" > "$LOCK/owner"; }
# the list: "<md5>  /root/<path>"  ->  live path and archive path
live() { echo "$ROOT${1#/root}"; }
arcp() { echo "$ARC${1#/root}"; }
LIST="$KDIR/MOVE_LIST.md5"
put_back() { local r=0 h p l a
  while read -r h p; do [ -n "$p" ] || continue; l="$(live "$p")"; a="$(arcp "$p")"
    [ -f "$a" ] || continue
    if [ -e "$l" ]; then say "   !! $(basename "$l") is at both places - left as is"; r=1; continue; fi
    mv -f "$a" "$l" && [ "$(m5 "$l")" = "$h" ] && say "   back: ${p#/root/}" || { say "   !! NOT back: ${p#/root/}"; r=1; }
  done < "$LIST"
  [ $r = 0 ] && CHANGED=0; return $r; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; say "   Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; fi
  release; rm -rf "${SCR:?}"; }
trap on_exit EXIT
on_sig() { say "!! interrupted"; exit 1; }
trap on_sig INT TERM HUP
healths() { echo "portal $(hz "$RPORT" /portal/health) finance $(hz "$FPORT" /finance/healthz)"; }

if [ "${1:-}" = "--undo" ]; then
  n=0; while read -r h p; do [ -f "$(arcp "$p")" ] && n=$((n+1)); done < "$LIST"
  [ $n = 0 ] && { say "-- $KIT: nothing in $ARC to put back; nothing to undo"; exit 0; }
  take_lock "--undo:" undo; CHANGED=1; put_back || { release; say "!! --undo incomplete - tell Claude"; exit 1; }
  FINISHED=1; release; say "$KIT: UNDONE ($n files back where they were; $(healths))."; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing changed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/5] KIT_ID.txt names another kit - nothing changed"
[ "$(grep -c . "$LIST")" = 35 ] || stop "!! [1/5] the list does not hold 35 files - nothing changed"
say "   [1/5] kit sums ok, 35 files listed"

here=0; gone=0
while read -r h p; do l="$(live "$p")"; a="$(arcp "$p")"
  if [ -f "$l" ]; then [ "$(m5 "$l")" = "$h" ] || stop "!! [2/5] ${p#/root/} is $(m5 "$l" | cut -c1-8), not ${h:0:8} - it changed after this kit was built. Nothing changed. Tell Claude."; here=$((here+1))
  elif [ -f "$a" ] && [ "$(m5 "$a")" = "$h" ]; then gone=$((gone+1))
  else stop "!! [2/5] ${p#/root/} is neither in its place nor in the archive - nothing changed. Tell Claude."; fi
done < "$LIST"
[ $here = 0 ] && { say "$KIT: ALREADY in place (all 35 in $ARC) - nothing to do"; exit 0; }
[ $gone = 0 ] || stop "!! [2/5] $gone of the files are already in the archive and $here are not - a half run. Nothing changed. Tell Claude."
say "   [2/5] the ground: all 35 at their md5"

# [3/5] nothing on the box may name them: code under $ROOT, the crontab, systemd, cron.d, /usr/local/bin, running processes
awk '{print $2}' "$LIST" | sed "s|^/root|$ROOT|" > "$SCR/self"
grep -rIowF -f "$KDIR/STEMS.txt" --include='*.py' --include='*.sh' --include='*.service' --include='*.timer' --include='*.conf' --include='*.html' --include='*.js' \
  --exclude='*.bak*' --exclude-dir=deploy --exclude-dir=_archive --exclude-dir=_retired --exclude-dir='_to_delete*' --exclude-dir=venv --exclude-dir=__pycache__ --exclude-dir=recordings-archive --exclude-dir=wa_logs \
  "$ROOT" "$ETC/systemd/system" "$ETC/cron.d" "$ULB" 2>/dev/null | sort -u > "$SCR/hits_all"
grep -rIlF "wa/staff_ledger" --include='*.py' --include='*.sh' --include='*.service' --exclude='*.bak*' --exclude-dir=deploy --exclude-dir=_archive --exclude-dir=_retired --exclude-dir='_to_delete*' --exclude-dir=venv \
  "$ROOT" "$ETC/systemd/system" 2>/dev/null | sed 's|$|:wa/staff_ledger|' >> "$SCR/hits_all"
: > "$SCR/hits"; OLD=0
while IFS= read -r x; do f="${x%%:*}"; grep -qxF "$f" "$SCR/self" && continue
  case "$(basename "$f")" in   # v2 (his 06:54 screen): an old one-time patcher or a dated backup copy naming another old file is not a user
    patch_*_s[0-9]*.py|*BACKUP*) OLD=$((OLD+1)); continue;; esac
  echo "$x" >> "$SCR/hits"; done < "$SCR/hits_all"
$CRON_CMD 2>/dev/null | grep -owF -f "$KDIR/STEMS.txt" | sed 's|^|crontab:|' >> "$SCR/hits"
$PS_CMD 2>/dev/null | grep -v "s1557\|S1557" | grep -owF -f "$KDIR/STEMS.txt" | sed 's|^|running:|' >> "$SCR/hits"
if [ -s "$SCR/hits" ]; then say "!! [3/5] something on the box still names these files - nothing changed. Tell Claude:"; head -40 "$SCR/hits" | sed 's|^|     |'; release; exit 1; fi
say "   [3/5] the box re-checked: nothing names them (code, crontab, systemd, cron.d, running; $OLD mention(s) in old patchers or backup copies, not users)"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/5]" install
mkdir -p "$ARC" && chmod 700 "$(dirname "$ARC")" "$ARC" || stop "!! [4/5] cannot make $ARC - nothing changed"
CHANGED=1; n=0
while read -r h p; do l="$(live "$p")"; a="$(arcp "$p")"
  mkdir -p "$(dirname "$a")" && mv "$l" "$a" && [ ! -e "$l" ] && [ "$(m5 "$a")" = "$h" ] || restore "[4/5] ${p#/root/} did not move whole"
  n=$((n+1)); [ "${FORCE_RED_AT:-}" = "4" ] && [ $n = 3 ] && restore "[4/5] forced red (rehearsal)"
done < "$LIST"
{ echo "# S1557 (the parent, S758, 23-Dec-2026): moved here from their places, nothing named them. Undo: the kit's --undo."; cat "$LIST"; } > "$ARC/MOVED_S1557.md5"
say "   [4/5] moved and read back: $n files in $ARC"
H="$(healths)"; echo "$H" | grep -qE "(portal|finance) [^2]" && restore "[5/5] health: $H"
[ "${FORCE_RED_AT:-}" = "5" ] && restore "[5/5] forced red (rehearsal)"
FINISHED=1; CHANGED=0; release
P="$($PLAN_CMD 2>&1 | tail -1)"
say "   [5/5] $H . the plan card: ${P:0:100}"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_$KIT.sh --undo"
