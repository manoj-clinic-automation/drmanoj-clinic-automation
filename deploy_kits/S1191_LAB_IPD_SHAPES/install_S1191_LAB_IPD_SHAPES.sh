#!/bin/bash
# =============================================================================
#  install_S1191_LAB_IPD_SHAPES.sh · kit S1191 (08-Dec-2026, NK Pathology session 659) · on S1190 part 1.
#   /root/labdata/lab_reader.py 35f05c65 -> TO: the IPD pattern takes 'IPD NO=9', 'IPD N0=9', 'IPDNO=9'; every bill's
#   IPD is read again once from its Oth_refno and the admissions rebuilt; '--wait' for the install's own pass.
#   No other file, no crontab change, no restart.
#  [3/6] = the walk on made-up copies (28 checks) and the control (6 mutants must go red).
#  [5/6] = a pass that WAITS for the cron's pass (it may be reading the old 2024/2025 files), then the counts.
#  One line (keeps running if the window closes; its output also in /root/deploy/S1191_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1191kit && \cp -rp /root/deploy/repo/deploy_kits/S1191_LAB_IPD_SHAPES /tmp/s1191kit && : > /root/deploy/S1191_install.log && (setsid nohup bash /tmp/s1191kit/install_S1191_LAB_IPD_SHAPES.sh > /root/deploy/S1191_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1191_install.log)
# =============================================================================
set -u
KIT="S1191_LAB_IPD_SHAPES"
KDIR="$(cd "$(dirname "$0")" && pwd)"
LAB="${LAB:-/root/labdata}"; RPY="${RPY:-$LAB/rvenv/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; CRONTAB="${CRONTAB:-crontab}"
FROM="35f05c65"; F="$LAB/lab_reader.py"; BAK="$LAB/lab_reader.py.bak_S1191_$FROM"
WALK_MIN="${WALK_MIN:-28}"; CONTROL_MIN="${CONTROL_MIN:-6}"; MINB="${MINB:-7536}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1191_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
TO=$(awk '$2=="labdata/lab_reader.py"{print $1}' "$KDIR/TO_PINS.md5")
say() { echo "$@"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  LAB="$LAB" bash "$KDIR/undo_s1191.sh" 2>&1 | sed 's/^/   /'; say "   Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
walk() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 300 "$RPY" -u -W ignore -B "$KDIR/walk_s1191.py" "$KDIR/to" ${1:-} 2>&1); }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ "$(m5 "$KDIR/to/lab_reader.py")" = "$TO" ] || { say "!! [1/6] the kit's lab_reader.py is not at its TO pin - nothing installed"; exit 1; }
if [ "$(m5 "$F")" = "$TO" ]; then say "$KIT: ALREADY INSTALLED - lab_reader.py at its TO pin."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
[ "$(m5 "$F" | cut -c1-8)" = "$FROM" ] || stop "!! [2/6] $F is $(m5 "$F" | cut -c1-8), not $FROM - STOP, nothing installed. Tell Claude."
[ -s "$LAB/lab.db" ] || stop "!! [2/6] $LAB/lab.db is not there - STOP, nothing installed. Tell Claude."
"$CRONTAB" -l 2>/dev/null | grep -q -F "# S1190_LAB_READER" || stop "!! [2/6] the reader's crontab line is not there - STOP, nothing installed. Tell Claude."
for f in to/lab_reader.py walk_s1191.py; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$RPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile - nothing installed"; done
say "[2/6] lab_reader.py at its FROM pin $FROM; lab.db and the crontab line there; the kit compiles"
nred=0; W0=""; for m in noprec ipd fy noindex oldipd noreipd; do R=$(walk $m | tail -1); W0="$W0 $m:${R#WALK }"; case "$R" in "WALK "*) a=${R#WALK }; [ "${a%%/*}" != "${a#*/}" ] && nred=$((nred+1)) || true;; esac; done
[ "$nred" -ge "$CONTROL_MIN" ] || stop "!! [3/6] the control: only $nred of 6 mutants went red ($W0) - nothing installed"
W1=$(walk); R1=$(echo "$W1" | tail -1)
case "$R1" in "WALK "*) a=${R1#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ] || { echo "$W1" | grep -E "^RED" | head -8 | cut -c1-260; stop "!! [3/6] the walk: $R1 - nothing installed"; };;
  *) echo "$W1" | tail -4 | cut -c1-220; stop "!! [3/6] the walk did not finish: $R1 - nothing installed";; esac
say "[3/6] the walk on made-up copies: $R1; the control: $nred of 6 mutants red ($W0)"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
PLACING=1
cp -p "$F" "$BAK" || restore "the backup"
S="$LAB/.lab_reader.py.s1191"; { cat "$KDIR/to/lab_reader.py" > "$S" && chmod 700 "$S" && mv -f "$S" "$F"; } || restore "placing lab_reader.py"
[ "$(m5 "$F")" = "$TO" ] || restore "the read back of lab_reader.py"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
say "[4/6] lab_reader.py placed and read back (backup $(basename "$BAK"))"
say "[5/6] a pass that waits for the cron's pass (it may be reading the old 2024/2025 files -- up to ~20 minutes) ..."
P5=$(cd "$LAB" && LAB_HOME="$LAB" TZ=Asia/Kolkata timeout 3000 "$RPY" -B "$F" run --wait 2>&1 | grep -v "overflow record"); rc=$?
echo "$P5" | sed 's/^/   /' | cut -c1-300
[ $rc = 0 ] || restore "the pass ended $rc"
RP=$(cd "$LAB" && LAB_HOME="$LAB" "$RPY" -B "$F" report 2>&1); echo "$RP" | sed 's/^/   /' | cut -c1-500
NB=$(cd "$LAB" && "$RPY" -c "import sqlite3; c=sqlite3.connect('lab.db'); print(c.execute(\"SELECT v FROM settings WHERE k='ipd_rule'\").fetchone()[0], c.execute(\"SELECT COUNT(*) FROM bills\").fetchone()[0], c.execute(\"SELECT COUNT(*) FROM copies WHERE status='error'\").fetchone()[0])" 2>&1 | tail -1)
set -- $NB
[ "${1:-}" = S1191 ] && [ "${2:-0}" -ge "$MINB" ] && [ "${3:-1}" = 0 ] || restore "the live read: rule ${1:-?} . bills ${2:-?} . errors ${3:-?} (wanted S1191 . >= $MINB . 0)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
say "[5/6] live read: IPD rule $1 . bills $2 . copies in error $3"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1191.sh"
