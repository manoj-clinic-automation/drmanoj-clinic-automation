#!/bin/bash
# =============================================================================
#  install_S1193_LAB_ADMISSIONS.sh · kit S1193 (08-Dec-2026, NK Pathology session 659) · K2 data of S658_NK_BUILD_PLAN_FINAL.
#   NEW /root/labdata/lab_k2.py: the v2 discharge workbook loaded ONCE into admissions + dth_payments; the DTH statements
#   into stmt_lines; every admission joined to its visits (IPD + FY, else name in the dates = check, statement lines for
#   25-04-2025..25-03-2026 only). /root/labdata/lab_reader.py b834d055 -> TO: a workbook/statements zip is 'other'.
#   + one crontab line (# S1193_LAB_K2, minutes 7/22/37/52). No other file, no restart.
#  [3/6] = the walk on made-up workbooks, statements and bills (13 checks) and the control (5 mutants must go red).
#  [5/6] = a reader pass, then the first K2 pass on the live database, then the counts (never a name).
#  One line (keeps running if the window closes; its output also in /root/deploy/S1193_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1193kit && \cp -rp /root/deploy/repo/deploy_kits/S1193_LAB_ADMISSIONS /tmp/s1193kit && : > /root/deploy/S1193_install.log && (setsid nohup bash /tmp/s1193kit/install_S1193_LAB_ADMISSIONS.sh > /root/deploy/S1193_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1193_install.log)
# =============================================================================
set -u
KIT="S1193_LAB_ADMISSIONS"
KDIR="$(cd "$(dirname "$0")" && pwd)"
LAB="${LAB:-/root/labdata}"; RPY="${RPY:-$LAB/rvenv/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; CRONTAB="${CRONTAB:-crontab}"
FROM="b834d055"; F="$LAB/lab_reader.py"; BAK="$LAB/lab_reader.py.bak_S1193_$FROM"; K2="$LAB/lab_k2.py"
WALK_MIN="${WALK_MIN:-13}"; CONTROL_MIN="${CONTROL_MIN:-5}"
TAG="# S1193_LAB_K2"
CL1="7,22,37,52 * * * * [ -e $LAB/_off/K2_OFF ] || TZ=Asia/Kolkata $RPY -B $K2 pass >> $LAB/k2.log 2>&1 $TAG"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1193_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
cron_n() { "$CRONTAB" -l 2>/dev/null | grep -c -F -- "$TAG"; }
on_exit() { release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  LAB="$LAB" CRONTAB="$CRONTAB" bash "$KDIR/undo_s1193.sh" 2>&1 | sed 's/^/   /'; say "   Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
walk() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 300 "$RPY" -u -W ignore -B "$KDIR/walk_s1193.py" "$KDIR/to" ${1:-} 2>&1); }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for f in lab_reader.py lab_k2.py; do [ "$(m5 "$KDIR/to/$f")" = "$(to_of labdata/$f)" ] || { say "!! [1/6] the kit's $f is not at its TO pin - nothing installed"; exit 1; }; done
if [ "$(m5 "$K2")" = "$(to_of labdata/lab_k2.py)" ] && [ "$(m5 "$F")" = "$(to_of labdata/lab_reader.py)" ] && [ "$(cron_n)" = 1 ]; then say "$KIT: ALREADY INSTALLED."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
[ "$(m5 "$F" | cut -c1-8)" = "$FROM" ] || stop "!! [2/6] $F is $(m5 "$F" | cut -c1-8), not $FROM - STOP, nothing installed. Tell Claude."
[ -s "$LAB/lab.db" ] || stop "!! [2/6] $LAB/lab.db is not there - STOP, nothing installed. Tell Claude."
[ -e "$K2" ] && stop "!! [2/6] $K2 is there already and is not this kit's - STOP, nothing installed. Tell Claude."
"$CRONTAB" -l > "$SCR/cron.before" 2>/dev/null && [ -s "$SCR/cron.before" ] || stop "!! [2/6] root's crontab could not be read - nothing installed. Tell Claude."
grep -q -F "# S1190_LAB_READER" "$SCR/cron.before" || stop "!! [2/6] the reader's crontab line is not there - STOP. Tell Claude."
[ "$(cron_n)" = 0 ] || stop "!! [2/6] a line $TAG is in the crontab already - STOP, nothing installed. Tell Claude."
for f in to/lab_reader.py to/lab_k2.py walk_s1193.py; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$RPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile - nothing installed"; done
say "[2/6] lab_reader.py at its FROM pin $FROM; lab_k2.py new; lab.db, the crontab read; the kit compiles"
nred=0; W0=""; for m in noskip nogap noonce noipd noother; do R=$(walk $m | tail -1); W0="$W0 $m:${R#WALK }"; case "$R" in "WALK "*) a=${R#WALK }; [ "${a%%/*}" != "${a#*/}" ] && nred=$((nred+1)) || true;; *) nred=$((nred+1));; esac; done
[ "$nred" -ge "$CONTROL_MIN" ] || stop "!! [3/6] the control: only $nred of 5 mutants went red ($W0) - nothing installed"
W1=$(walk); R1=$(echo "$W1" | tail -1)
case "$R1" in "WALK "*) a=${R1#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ] || { echo "$W1" | grep -E "^RED" | head -8 | cut -c1-260; stop "!! [3/6] the walk: $R1 - nothing installed"; };;
  *) echo "$W1" | tail -4 | cut -c1-220; stop "!! [3/6] the walk did not finish: $R1 - nothing installed";; esac
say "[3/6] the walk on made-up workbooks, statements and bills: $R1; the control: $nred of 5 mutants red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
PLACING=1
cp -p "$F" "$BAK" || restore "the backup"
for f in lab_reader.py lab_k2.py; do S="$LAB/.$f.s1193"; { cat "$KDIR/to/$f" > "$S" && chmod 700 "$S" && mv -f "$S" "$LAB/$f"; } || restore "placing $f"
  [ "$(m5 "$LAB/$f")" = "$(to_of labdata/$f)" ] || restore "the read back of $f"; done
{ cat "$SCR/cron.before"; echo "$CL1"; } > "$SCR/cron.new" && "$CRONTAB" - < "$SCR/cron.new" && [ "$(cron_n)" = 1 ] || restore "the crontab line"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
say "[4/6] lab_reader.py and lab_k2.py placed and read back (backup $(basename "$BAK")); the crontab line in"
P5=$(cd "$LAB" && LAB_HOME="$LAB" TZ=Asia/Kolkata timeout 3000 "$RPY" -B "$F" run --wait 2>&1); rc=$?
echo "$P5" | grep -v "overflow record" | sed 's/^/   /' | cut -c1-300
[ $rc = 0 ] || restore "the reader pass ended $rc"
P6=$(cd "$LAB" && LAB_HOME="$LAB" TZ=Asia/Kolkata timeout 1800 "$RPY" -B "$K2" pass 2>&1); rc=$?
echo "$P6" | sed 's/^/   /' | cut -c1-300
[ $rc = 0 ] || restore "the first K2 pass ended $rc"
RP=$(cd "$LAB" && LAB_HOME="$LAB" "$RPY" -B "$K2" report 2>&1); echo "$RP" | sed 's/^/   /' | cut -c1-600
BAD=$(cd "$LAB" && "$RPY" -c "import sqlite3; c=sqlite3.connect('lab.db'); print(c.execute(\"SELECT COUNT(*) FROM k2_loads WHERE note LIKE 'ERROR%'\").fetchone()[0], c.execute(\"SELECT COUNT(*) FROM stmt_lines\").fetchone()[0], c.execute(\"SELECT COUNT(*) FROM copies WHERE status='error'\").fetchone()[0])" 2>&1 | tail -1)
set -- $BAD
[ "${1:-1}" = 0 ] && [ "${2:-0}" -ge "${MINS:-100}" ] && [ "${3:-1}" = 0 ] || restore "the live read: load errors ${1:-?} . statement lines ${2:-?} . copies in error ${3:-?} (wanted 0 . >= ${MINS:-100} . 0)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
say "[5/6] live read: load errors 0 . statement lines $2 . copies in error 0"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). The workbook is loaded by the next pass once it arrives. Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1193.sh"
