#!/bin/bash
# install_S1019_SERVER_BAK_TIDY.sh -- S1019 (the parent, S574, 30-Nov-2026; D1172 A0, the server half): the installers' backup files
#   (.bak_S<kit>...) under /root tidied ONCE now (his word 30-Nov 16:53: "with a one time clean-up to start with") and then every
#   Sunday 03:00 IST. Kept: anything under 30 days by the backup's own making time (ctime -- 'cp -p' keeps the old file's mtime),
#   the newest backup of every file, any kit named in /root/finance/server_tidy_keep.txt. Older finance.db backups removed (the 30
#   daily + monthly copies in /root/backups/finance and Drive's pinned month hold those days); every other older backup (code,
#   settings, every other database) put in ONE proven archive /root/backups/bak_archive/ first, then removed.
#   FILES (the parent's; TO_PINS.md5): NEW /root/finance/server_tidy.py . crontab + one line # S1019_SERVER_BAK_TIDY.
#   [1/6] kit sums  [2/6] the ground (no tidy yet, no cron line, the server clock's zone)  [3/6] walk_s1019 on a MADE-UP root: green
#   with the TO, RED with a 0-day copy (the control: a pending kit's backup would go); a dry look at the real /root (counts only)
#   [4/6] place, read back, the cron line in (crontab backup kept)  [5/6] THE ONE-TIME CLEAN-UP: the placed tidy run once, its
#   record read  [6/6] ON.  Any red in [4/6]: put back. A red in [5/6] removes nothing more (the tidy stops itself).  DRY=1: [1]-[3].
#   --undo: the cron line out and the script removed (removed backups stay removed; the code ones are in the archive).
#   cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1019kit && \cp -rp /root/deploy/repo/deploy_kits/S1019_SERVER_BAK_TIDY /tmp/s1019kit && bash /tmp/s1019kit/install_S1019_SERVER_BAK_TIDY.sh
set -u
KIT="S1019_SERVER_BAK_TIDY"; KDIR="$(cd "$(dirname "$0")" && pwd)"
DD="${DD:-/root/deploy}"; FD="${FD:-/root/finance}"; RT="${RT:-/root}"
VPY="${VPY:-/root/wa/venv/bin/python3}"
LOCK="${LOCK:-$DD/.claude_code_build.lock}"
CRONTAB="${CRONTAB:-crontab}"
T="$FD/server_tidy.py"; CTB="$RT/crontab.bak_S1019"
MARK="# S1019_SERVER_BAK_TIDY"
TT5="$(awk '$2=="to/server_tidy.py"{print $1}' "$KDIR/TO_PINS.md5")"
SCR="$(mktemp -d /tmp/s1019_inst.XXXXXX)"; chmod 700 "$SCR"; TOOK_LOCK=0; CHANGED=0; FINISHED=0
m5() { if [ -f "$1" ]; then md5sum "$1" | awk '{print $1}'; else echo ABSENT; fi; }
say() { echo "$@"; }
release() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stop() { say "$1"; release; exit 1; }
take_lock() { [ -d "$(dirname "$LOCK")" ] || stop "!! $1 $(dirname "$LOCK") does not exist - STOP. Tell Claude."
  mkdir "$LOCK" 2>/dev/null || stop "!! $1 another build holds $LOCK - try again in five minutes. Nothing changed."; TOOK_LOCK=1; echo "$KIT $$ $2" > "$LOCK/owner"; }
cron_has() { "$CRONTAB" -l 2>/dev/null | grep -cF "$MARK"; }
cron_out() { "$CRONTAB" -l 2>/dev/null > "$SCR/ct.now" || return 1; grep -vF "$MARK" "$SCR/ct.now" > "$SCR/ct.out"
  "$CRONTAB" "$SCR/ct.out" && [ "$(cron_has)" = 0 ]; }
put_back() { local r=0; [ "$(cron_has)" = 0 ] || cron_out || { say "   !! the cron line NOT out"; r=1; }
  rm -f "$T" "$FD/.server_tidy.py.s1019"; [ -e "$T" ] && { say "   !! $T NOT removed"; r=1; }; [ "$r" = 0 ] && { CHANGED=0; say "   put back: no script, no cron line"; }; return $r; }
restore() { trap '' INT TERM HUP; say "!! RED ($1) - putting back"; put_back; say "   Send a photo of this screen to Claude."; release; exit 1; }
on_exit() { trap '' INT TERM HUP
  if [ "$FINISHED" = 0 ] && [ "$CHANGED" = 1 ]; then say "!! the run ended before its proof - putting back"; put_back; fi
  release; rm -rf "${SCR:?}"; rm -f "$FD/.server_tidy.py.s1019"; }
trap on_exit EXIT
trap 'exit 130' INT TERM HUP

if [ "${1:-}" = "--undo" ]; then
  if [ ! -e "$T" ] && [ "$(cron_has)" = 0 ]; then say "-- $KIT is not installed; nothing to undo"; exit 0; fi
  h="$(m5 "$T")"; [ "$h" = "$TT5" ] || [ "$h" = ABSENT ] || stop "!! --undo: $T is ${h:0:8}, not S1019's (a later change?) - not undoing. Tell Claude."
  take_lock "--undo:" undo; CHANGED=1; put_back || { release; say "!! --undo incomplete - tell Claude"; exit 1; }
  FINISHED=1; release; say "$KIT: UNDONE (no weekly tidy; removed backups stay removed -- the code ones are in /root/backups/bak_archive/)"; exit 0
fi

cd "$KDIR" || stop "!! cannot enter $KDIR"
md5sum -c SUMS.md5 >/dev/null 2>&1 || stop "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || stop "!! [1/6] KIT_ID.txt names another kit - nothing installed"
[ -n "$TT5" ] && [ "$(m5 to/server_tidy.py)" = "$TT5" ] || stop "!! [1/6] the kit's file is not as built - nothing installed"
say "   [1/6] kit sums ok"
[ -x "$VPY" ] && [ -d "$FD" ] && [ -d "$FD/logs" ] && [ -d "$RT/backups" ] || stop "!! [2/6] $VPY, $FD/logs or $RT/backups is missing - STOP. Tell Claude."
if [ "$(m5 "$T")" = "$TT5" ] && [ "$(cron_has)" = 1 ]; then say "$KIT: ALREADY in place - nothing to do"; exit 0; fi
[ -e "$T" ] && stop "!! [2/6] $T already exists ($(m5 "$T" | cut -c1-8)) - STOP. Tell Claude."
[ "$(cron_has)" = 0 ] || stop "!! [2/6] a cron line $MARK is already there - STOP. Tell Claude."
ZN="$(env -u TZ date +%z)"; case "$ZN" in +0000) WHEN="30 21 * * 6";; +0530) WHEN="0 3 * * 0";; *) stop "!! [2/6] the server clock's zone is $ZN, neither UTC nor IST - STOP. Tell Claude.";; esac
LINE="$WHEN [ -e /root/finance/_off/ALL_OFF ] || flock -n /tmp/server_tidy.lock $VPY -B $T --run >> $FD/logs/server_tidy.log 2>&1 $MARK"
say "   [2/6] the ground: no tidy yet, no cron line; server clock $ZN: weekly at '$WHEN' = Sunday 03:00 IST"
W="$(cd "$SCR" && "$VPY" -B "$KDIR/walk_s1019.py" "$KDIR/to/server_tidy.py" 2>&1)"
sed 's/"ST_AGE_DAYS", "30"/"ST_AGE_DAYS", "0"/' "$KDIR/to/server_tidy.py" > "$SCR/control.py"
WC="$(cd "$SCR" && "$VPY" -B "$KDIR/walk_s1019.py" "$SCR/control.py" 2>&1)"
echo "$W" | grep -q "^FAIL" && { echo "$W" | grep FAIL | head -8; stop "!! [3/6] walk_s1019 is not all green here - nothing installed. Send a photo to Claude."; }
echo "$W" | tail -1 | grep -q "^WALK S1019 " || { echo "$W" | tail -5; stop "!! [3/6] walk_s1019 did not finish - nothing installed. Send a photo to Claude."; }
echo "$WC" | grep -q "^FAIL W7" || stop "!! [3/6] the control (a 0-day copy) did not go red on the pending kit - nothing installed"
DRYL="$(cd "$SCR" && timeout 600 "$VPY" -B "$KDIR/to/server_tidy.py" 2>&1 | tail -1)"
echo "$DRYL" | grep -q "^TIDY DRY" || stop "!! [3/6] the dry look at $RT did not answer: $DRYL - nothing installed"
say "   [3/6] $(echo "$W" | tail -1) on a made-up root; control red ($(echo "$WC" | tail -1))"
say "   [3/6] the dry look at $RT: $DRYL"
[ "${DRY:-0}" = 1 ] && { say "$KIT: DRY ok - nothing changed"; exit 0; }

take_lock "[4/6]" install
"$CRONTAB" -l > "$SCR/ct.before" 2>/dev/null || stop "!! [4/6] the crontab could not be read - nothing placed"
\cp -p "$SCR/ct.before" "$CTB" && chmod 600 "$CTB" && cmp -s "$SCR/ct.before" "$CTB" || stop "!! [4/6] the crontab backup did not read back - nothing placed"
CHANGED=1
\cp "$KDIR/to/server_tidy.py" "$FD/.server_tidy.py.s1019" && chmod 644 "$FD/.server_tidy.py.s1019" && mv -f "$FD/.server_tidy.py.s1019" "$T" && [ "$(m5 "$T")" = "$TT5" ] || restore "[4/6] the script did not read back"
[ "${FORCE_KILL_AT:-}" = "4" ] && kill -TERM $$
{ cat "$SCR/ct.before"; [ -s "$SCR/ct.before" ] && [ -n "$(tail -c1 "$SCR/ct.before")" ] && echo; echo "$LINE"; } > "$SCR/ct.new"
"$CRONTAB" "$SCR/ct.new" && [ "$(cron_has)" = 1 ] || restore "[4/6] the cron line did not go in"
"$CRONTAB" -l | grep -vF "$MARK" | cmp -s - <(grep -vF "$MARK" "$SCR/ct.before") || restore "[4/6] the crontab changed beyond the one line"
[ "${FORCE_RED_AT:-}" = "4" ] && restore "[4/6] forced red (rehearsal)"
say "   [4/6] placed and read back: server_tidy.py $(m5 "$T" | cut -c1-8) . cron line in (crontab backup $CTB)"
release; FINISHED=1; CHANGED=0
say "   [5/6] the one-time clean-up is running (a minute or two)..."
OUT="$(cd "$SCR" && timeout 1500 flock -n /tmp/server_tidy.lock "$VPY" -B "$T" --run 2>&1 | tail -1)"
CHK="$(cd "$SCR" && "$VPY" -B "$T" --check 2>&1 | tail -1)"
say "   [5/6] $CHK"
case "$CHK" in "TIDY DONE "*) ;;
  "TIDY HELD "*) say "   !! HELD - the kit stays in; the reason is in the line above; the Sunday run tries again. Tell Claude.";;
  *) say "   !! the clean-up did not finish cleanly ($OUT) - the kit stays in; nothing is removed that was not proven. Tell Claude.";; esac
say "   [6/6] ON: every Sunday 03:00 IST; the record reaches the owner's day page with the next nightly bundle"
say "$KIT: INSTALLED. Undo: bash /root/deploy/repo/deploy_kits/$KIT/install_S1019_SERVER_BAK_TIDY.sh --undo"
