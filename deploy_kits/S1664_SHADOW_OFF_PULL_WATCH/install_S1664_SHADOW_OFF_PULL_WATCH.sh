#!/bin/bash
# =============================================================================
#  install_S1664_SHADOW_OFF_PULL_WATCH.sh . kit S1664 (26-Dec-2026, Sanjeevni session 769) . the parent's D10 review, items 2 and 3.
#   ON THE SERVER (this script): marg_shadow.py (S240 phase 1b) retired -- its two cron lines (23:20 and 06:20, # S240_MARG_SHADOW) out
#   of root's crontab, nothing else in it touched. The module /root/marg_ingest/marg_shadow.py stays; shadow_last.json stays as its
#   last record. It wrote 'differs 151 of 374' against a 03-Sep baseline twice a day that nobody read.
#   ON MANOJZ (not this script; placed by Claude through the file tools on 26-Dec): D:\Downloads\margsync\MargPull\pull_watchdog.py
#   8d7fc79d -> c248b8b5 -- while a pull runs it judges the previous pull's end instead of 'unknown' (the copy is in manojz/).
#  No file of /root changes; no restart. Seconds.
#  One word from the phone:  publish S1664   (DRY=1 before bash: gates only.)
#  Undo: bash /root/deploy/repo/deploy_kits/S1664_SHADOW_OFF_PULL_WATCH/undo_s1664.sh
# =============================================================================
KIT="S1664_SHADOW_OFF_PULL_WATCH"; TAG="# S240_MARG_SHADOW"
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; BAKDIR="${BAKDIR:-/root/deploy}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1664_inst_$STAMP"; TOOK_LOCK=0
say() { echo "$@"; }
cl() { if [ -n "${CRON_FILE:-}" ]; then cat "$CRON_FILE"; else crontab -l 2>/dev/null; fi; }
cw() { if [ -n "${CRON_FILE:-}" ]; then cat "$1" > "$CRON_FILE"; else crontab "$1"; fi; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
trap 'release_lock; rm -rf "${SCR:?}"' EXIT
stop() { say "$1"; release_lock; exit 1; }
cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/3] SUMS.md5 gate failed - kit corrupt, nothing changed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/3] KIT_ID.txt names another kit - nothing changed"; exit 1; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing changed"; exit 1; }
cl > "$SCR/before.txt"; [ -s "$SCR/before.txt" ] || { say "!! [1/3] root's crontab reads empty - nothing changed. Tell Claude."; exit 1; }
N=$(grep -c "marg_ingest/marg_shadow.py" "$SCR/before.txt")
[ "$N" = 0 ] && { say "$KIT: ALREADY INSTALLED - no marg_shadow line in root's crontab."; exit 0; }
if [ "${DRY:-0}" = 1 ]; then say "[1/3] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/3] kit gates green; the build lock taken by $KIT"
else say "!! [1/3] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing changed. Run it again in five minutes."; exit 3; fi
grep "marg_ingest/marg_shadow.py" "$SCR/before.txt" > "$SCR/found.txt"
cmp -s "$SCR/found.txt" "$KDIR/shadow_lines.txt" || stop "!! [2/3] the marg_shadow lines in root's crontab are not the two this kit was built on ($N found) - STOP, nothing changed. Tell Claude."
grep -vxF -f "$KDIR/shadow_lines.txt" "$SCR/before.txt" > "$SCR/after.txt"
[ "$(( $(wc -l < "$SCR/before.txt") - $(wc -l < "$SCR/after.txt") ))" = 2 ] || stop "!! [2/3] taking the two lines out would not leave every other line - STOP, nothing changed"
[ -s "$ROOT/marg_ingest/marg_shadow.py" ] || stop "!! [2/3] /root/marg_ingest/marg_shadow.py is not there - STOP, nothing changed. Tell Claude."
say "[2/3] root's crontab: the two marg_shadow lines found as built ($(wc -l < "$SCR/before.txt") lines); every other line stays"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate green; NOTHING changed"; exit 0; fi
BAK="$BAKDIR/crontab_before_S1664_$STAMP.txt"
\cp "$SCR/before.txt" "$BAK" && cmp -s "$BAK" "$SCR/before.txt" || stop "!! [3/3] could not back up root's crontab - nothing changed"
cw "$SCR/after.txt" || { cw "$BAK"; stop "!! [3/3] the new crontab was refused - the old one put back ($(cl | grep -c marg_shadow) marg_shadow lines). Send a photo to Claude."; }
cl > "$SCR/read.txt"
if ! cmp -s "$SCR/read.txt" "$SCR/after.txt" || [ "${REHEARSE_RED_AT:-}" = 3 ]; then
  cw "$BAK"; cl > "$SCR/back.txt"
  stop "!! [3/3] the crontab did not read back as written - the old one put back ($(cmp -s "$SCR/back.txt" "$BAK" && echo 'byte for byte' || echo 'NOT the same')). Send a photo to Claude."
fi
release_lock
say "[3/3] root's crontab: 2 lines out, $(wc -l < "$SCR/read.txt") lines left, read back as written (backup $BAK); marg_shadow.py and $( [ -f "$ROOT/marg_ingest/shadow_last.json" ] && echo 'shadow_last.json kept' || echo 'no shadow_last.json (nothing to keep)')"
say "$KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). marg_shadow.py no longer runs at 23:20 and 06:20. Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1664.sh"
