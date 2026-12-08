#!/bin/bash
# =============================================================================
#  install_S1190_LAB_DISCHARGE_REGISTER.sh · kit S1190 part 1 (08-Dec-2026, NK Pathology session 659) · K1 of
#   S658_NK_BUILD_PLAN_FINAL v1.2: the lab reader. NEW /root/labdata/lab_reader.py + lab_health.py (NK's own folder);
#   the database /root/labdata/lab.db made by its first pass; + one crontab line (# S1190_LAB_READER, every 15 min).
#   No existing file changed; no service restarted; lab_door.py only read (its snapshot index).
#  [3/6] = the walk on MADE-UP Labmate copies with the reader's own python, and the control (4 mutants must go red).
#  [5/6] = the first pass on the live copies (the newest live copy only; archive copies are left to the cron), then
#          the counts: copies, bills per year, IPDs per FY, Oth_refno shapes -- counts only, never a name.
#  One line (keeps running if the window closes; its output also in /root/deploy/S1190_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1190kit && \cp -rp /root/deploy/repo/deploy_kits/S1190_LAB_DISCHARGE_REGISTER /tmp/s1190kit && : > /root/deploy/S1190_install.log && (setsid nohup bash /tmp/s1190kit/install_S1190_LAB_DISCHARGE_REGISTER.sh > /root/deploy/S1190_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1190_install.log)
#  (DRY=1 before bash: every gate, the walk and the control; NOTHING written.)
# =============================================================================
set -u
KIT="S1190_LAB_DISCHARGE_REGISTER"
KDIR="$(cd "$(dirname "$0")" && pwd)"
LAB="${LAB:-/root/labdata}"; RPY="${RPY:-$LAB/rvenv/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; CRONTAB="${CRONTAB:-crontab}"
DOOR="${DOOR:-/root/finance/lab_door.py}"; DOOR_PIN="1410793e"
WALK_MIN="${WALK_MIN:-18}"; CONTROL_MIN="${CONTROL_MIN:-4}"
TAG="# S1190_LAB_READER"
CL1="*/15 * * * * [ -e $LAB/_off/READER_OFF ] || TZ=Asia/Kolkata $RPY -B $LAB/lab_reader.py run >> $LAB/reader.log 2>&1 $TAG"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1190_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
cron_n() { "$CRONTAB" -l 2>/dev/null | grep -c -F -- "$TAG"; }
on_exit() { release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  LAB="$LAB" CRONTAB="$CRONTAB" bash "$KDIR/undo_s1190.sh" 2>&1 | sed 's/^/   /'
  say "   Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
walk() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 300 "$RPY" -u -W ignore -B "$KDIR/walk_s1190.py" "$KDIR/to" ${1:-} 2>&1); }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for f in lab_reader.py lab_health.py; do [ "$(m5 "$KDIR/to/$f")" = "$(to_of labdata/$f)" ] || { say "!! [1/6] the kit's $f is not at its TO pin - nothing installed"; exit 1; }; done
if [ "$(m5 "$LAB/lab_reader.py")" = "$(to_of labdata/lab_reader.py)" ] && [ "$(cron_n)" = 1 ]; then say "$KIT: ALREADY INSTALLED - lab_reader.py at its TO pin and the crontab line in."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
[ -d "$LAB/incoming" ] || stop "!! [2/6] $LAB/incoming is not there - STOP, nothing installed. Tell Claude."
[ -s "$LAB/incoming/snapshots.json" ] || stop "!! [2/6] the door's snapshot index is not there - STOP, nothing installed. Tell Claude."
[ -x "$RPY" ] || stop "!! [2/6] the reader's python $RPY is not there - STOP, nothing installed. Tell Claude."
AP=$("$RPY" -c "import access_parser, sqlite3; print('ok', sqlite3.sqlite_version)" 2>&1 | tail -1)
case "$AP" in "ok 3."*) v=${AP#ok }; mi=$(echo "$v" | cut -d. -f2); [ "$mi" -ge 24 ] || stop "!! [2/6] sqlite $v is older than 3.24 - STOP. Tell Claude.";;
  *) stop "!! [2/6] the reader's python cannot import access_parser ($AP) - STOP, nothing installed. Tell Claude.";; esac
[ "$(m5 "$DOOR" | cut -c1-8)" = "$DOOR_PIN" ] || stop "!! [2/6] $DOOR is $(m5 "$DOOR" | cut -c1-8), not $DOOR_PIN - changed after this kit was built. STOP, nothing installed. Tell Claude."
for f in lab_reader.py lab_health.py lab.db; do [ -e "$LAB/$f" ] && stop "!! [2/6] $LAB/$f is there already and is not this kit's - STOP, nothing installed. Tell Claude."; done
"$CRONTAB" -l > "$SCR/cron.before" 2>/dev/null && [ -s "$SCR/cron.before" ] || stop "!! [2/6] root's crontab could not be read - nothing installed. Tell Claude."
[ "$(cron_n)" = 0 ] || stop "!! [2/6] a line $TAG is in the crontab already - STOP, nothing installed. Tell Claude."
for f in to/lab_reader.py to/lab_health.py walk_s1190.py; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$RPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $RPY - nothing installed"; done
MEM=$(awk '/MemAvailable/{printf "%d", $2/1024}' /proc/meminfo)
say "[2/6] the door at its pin; the reader's python with access_parser, $AP; the two files and lab.db new; the crontab read; memory free ${MEM} MB"
nred=0; W0=""; for m in noprec ipd fy noindex; do R=$(walk $m | tail -1); W0="$W0 $m:${R#WALK }"; case "$R" in "WALK "*) a=${R#WALK }; [ "${a%%/*}" != "${a#*/}" ] && nred=$((nred+1)) || true;; esac; done
[ "$nred" -ge "$CONTROL_MIN" ] || stop "!! [3/6] the control: only $nred of 4 mutants went red ($W0) - nothing installed"
W1=$(walk); R1=$(echo "$W1" | tail -1)
case "$R1" in "WALK "*) a=${R1#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ] || { echo "$W1" | grep -E "^RED" | head -8 | cut -c1-260; stop "!! [3/6] the walk: $R1 - nothing installed"; };;
  *) echo "$W1" | tail -4 | cut -c1-220; stop "!! [3/6] the walk did not finish: $R1 - nothing installed";; esac
say "[3/6] the walk on made-up copies: $R1; the control: $nred of 4 mutants red ($W0)"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
PLACING=1
for f in lab_reader.py lab_health.py; do S="$LAB/.$f.s1190"
  { cat "$KDIR/to/$f" > "$S" && chmod 700 "$S" && mv -f "$S" "$LAB/$f"; } || restore "placing $f"
  [ "$(m5 "$LAB/$f")" = "$(to_of labdata/$f)" ] || restore "the read back of $f"; done
{ cat "$SCR/cron.before"; echo "$CL1"; } > "$SCR/cron.new" && "$CRONTAB" - < "$SCR/cron.new" && [ "$(cron_n)" = 1 ] || restore "the crontab line"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
say "[4/6] lab_reader.py and lab_health.py placed and read back (mode 700); the crontab line in (every 15 minutes)"
say "[5/6] the first pass on the newest live copy (a few minutes) ..."
P5=$(cd "$LAB" && LAB_HOME="$LAB" TZ=Asia/Kolkata timeout 1800 "$RPY" -B "$LAB/lab_reader.py" run --now --live-only 2>&1); rc=$?
echo "$P5" | sed 's/^/   /' | cut -c1-300
[ $rc = 0 ] || restore "the first pass ended $rc"
RP=$(cd "$LAB" && LAB_HOME="$LAB" "$RPY" -B "$LAB/lab_reader.py" report 2>&1)
echo "$RP" | sed 's/^/   /' | cut -c1-400
NB=$(cd "$LAB" && "$RPY" -c "import sqlite3; c=sqlite3.connect('lab.db'); print(c.execute(\"SELECT COUNT(*) FROM bills\").fetchone()[0], c.execute(\"SELECT COUNT(*) FROM copies WHERE status='read'\").fetchone()[0], c.execute(\"SELECT COUNT(*) FROM copies WHERE status='error'\").fetchone()[0], c.execute(\"SELECT COUNT(DISTINCT substr(bill_date,1,4)) FROM bills WHERE substr(bill_date,1,4) IN ('2023','2026')\").fetchone()[0])" 2>&1 | tail -1)
set -- $NB
[ "${1:-0}" -ge 7000 ] && [ "${2:-0}" -ge 1 ] && [ "${3:-1}" = 0 ] && [ "${4:-0}" = 2 ] || restore "the live read: bills ${1:-?} . copies read ${2:-?} . errors ${3:-?} . years 2023+2026 ${4:-?} (wanted >= 7000 . >= 1 . 0 . 2)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
say "[5/6] live read: bills $1 . copies read $2 . errors $3; health: $(cd "$LAB" && LAB_HEALTH="$LAB/reader_health.json" "$RPY" -B "$LAB/lab_health.py")"
say "[6/6] $KIT part 1 INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). The old 2024/2025 files are read by the next passes as they arrive. Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1190.sh"
