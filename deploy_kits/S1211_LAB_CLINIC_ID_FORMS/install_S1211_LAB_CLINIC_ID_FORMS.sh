#!/bin/bash
# =============================================================================
#  install_S1211_LAB_CLINIC_ID_FORMS.sh . kit S1211 (09-Dec-2026, NK Pathology session 666; the owner 14:15: "clinic id is
#  along with name, brackets might not be there sometimes"; j_cidshape_S666 measured 7,546 names on the lab PC).
#   lab.db's bills.clinic_id taken in every form staff type it: any bracket ( [ { <, closed by any bracket or left open,
#   or a bare 3-7 digit number at the end; never an age ("(2 YRS)", "5M"). Re-filled once from the names (rule cid_rule
#   = S1211), no change logged. /root/labdata/lab_reader.py ea840a01 -> TO. No service restart (cron # S1190_LAB_READER).
#  [3/6] the walk on made-up Labmate copies (7) + the control (3 mutants red) + the S1210 walk (8), the S1207 walk (11)
#        and the S1204 walk (17) on the new reader.
#  [5/6] one reader pass (the one re-fill), then live_s1211.py: the rule recorded, clinic IDs >= the S1210 count, all
#        plain numbers, today's block, no copy in error -- counts only.
#  One line (keeps running if the window closes; its output also in /root/deploy/S1211_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1211kit && \cp -rp /root/deploy/repo/deploy_kits/S1211_LAB_CLINIC_ID_FORMS /tmp/s1211kit && : > /root/deploy/S1211_install.log && (setsid nohup bash /tmp/s1211kit/install_S1211_LAB_CLINIC_ID_FORMS.sh > /root/deploy/S1211_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1211_install.log)
# =============================================================================
set -u
KIT="S1211_LAB_CLINIC_ID_FORMS"
KDIR="$(cd "$(dirname "$0")" && pwd)"
LAB="${LAB:-/root/labdata}"; PY="${PY:-/usr/bin/python3}"; RPY="${RPY:-$LAB/rvenv/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; CRONTAB="${CRONTAB:-crontab}"
K1204="${K1204:-/root/deploy/repo/deploy_kits/S1204_LAB_READER_RESULTS}"; K1207="${K1207:-/root/deploy/repo/deploy_kits/S1207_LAB_REQ_NO}"; K1210="${K1210:-/root/deploy/repo/deploy_kits/S1210_LAB_CLINIC_ID}"
R_FROM="ea840a01"
RWALK_MIN="${RWALK_MIN:-7}"; CONTROL_MIN="${CONTROL_MIN:-3}"; REG_MIN="${REG_MIN:-17}"; REG7_MIN="${REG7_MIN:-11}"; REG10_MIN="${REG10_MIN:-8}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1211_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$LAB/.lab_reader.py.s1211"; release_lock; rm -rf "${SCR:?}"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  LAB="$LAB" bash "$KDIR/undo_s1211.sh" 2>&1 | sed 's/^/   /'
  say "   Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
rwalk() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 300 "$RPY" -u -W ignore -B "$KDIR/walk_reader_s1211.py" "$KDIR/to" ${1:-} 2>&1); }
red() { case "$1" in "WALK "*) a=${1#WALK }; [ "${a%%/*}" != "${a#*/}" ];; *) true;; esac; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ "$(m5 "$KDIR/to/lab_reader.py")" = "$(to_of labdata/lab_reader.py)" ] || { say "!! [1/6] the kit's lab_reader.py is not at its TO pin - nothing installed"; exit 1; }
if [ "$(m5 "$LAB/lab_reader.py")" = "$(to_of labdata/lab_reader.py)" ]; then say "$KIT: ALREADY INSTALLED."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
[ "$(m5 "$LAB/lab_reader.py" | cut -c1-8)" = "$R_FROM" ] || stop "!! [2/6] $LAB/lab_reader.py is $(m5 "$LAB/lab_reader.py" | cut -c1-8), not $R_FROM - STOP, nothing installed. Tell Claude."
[ "$(m5 "$KDIR/was/lab_reader.py" | cut -c1-8)" = "$R_FROM" ] || stop "!! [2/6] the kit's was/lab_reader.py is not the live file - nothing installed"
[ -s "$LAB/lab.db" ] || stop "!! [2/6] $LAB/lab.db is not there - STOP. Tell Claude."
"$CRONTAB" -l 2>/dev/null | grep -q -F "# S1190_LAB_READER" || stop "!! [2/6] the reader's crontab line is not there - STOP. Tell Claude."
[ -s "$K1210/walk_reader_s1210.py" ] && [ -s "$K1210/was/lab_reader.py" ] || stop "!! [2/6] the S1210 kit folder (its walk) is not at $K1210 - nothing installed"
[ -s "$K1207/walk_reader_s1207.py" ] && [ -s "$K1207/was/lab_reader.py" ] || stop "!! [2/6] the S1207 kit folder (its walk) is not at $K1207 - nothing installed"
[ -s "$K1204/walk_reader_s1204.py" ] && [ -s "$K1204/to/lab_state_export.py" ] || stop "!! [2/6] the S1204 kit folder (its walk) is not at $K1204 - nothing installed"
for f in to/lab_reader.py walk_reader_s1211.py; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$RPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile - nothing installed"; done
PYTHONPYCACHEPREFIX="$SCR/pyc" "$PY" -W ignore -m py_compile "$KDIR/live_s1211.py" || stop "!! [2/6] live_s1211.py does not compile - nothing installed"
say "[2/6] lab_reader.py at $R_FROM; lab.db and the crontab line there; the kit compiles"
nred=0; W0=""
for m in nobare closedonly norefill; do R=$(rwalk $m | tail -1); W0="$W0 $m:${R#WALK }"; red "$R" && nred=$((nred+1)); done
[ "$nred" -ge "$CONTROL_MIN" ] || stop "!! [3/6] the control: only $nred of 3 mutants went red ($W0) - nothing installed"
W2=$(rwalk); R2=$(echo "$W2" | tail -1)
case "$R2" in "WALK "*) a=${R2#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$RWALK_MIN" ] || { echo "$W2" | grep -E "^RED" | head -6 | cut -c1-260; stop "!! [3/6] the walk: $R2 - nothing installed"; };;
  *) echo "$W2" | tail -4 | cut -c1-220; stop "!! [3/6] the walk did not finish: $R2 - nothing installed";; esac
REG="$SCR/reg"; mkdir -p "$REG/to" && \cp "$KDIR/to/lab_reader.py" "$K1204/to/lab_state_export.py" "$REG/to/" && \cp "$K1204/walk_reader_s1204.py" "$REG/" && \cp -r "$K1204/was" "$REG/was" \
  || stop "!! [3/6] could not set up the S1204 walk - nothing installed"
W3=$(cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 300 "$RPY" -u -W ignore -B "$REG/walk_reader_s1204.py" "$REG/to" 2>&1); R3=$(echo "$W3" | tail -1)
case "$R3" in "WALK "*) a=${R3#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$REG_MIN" ] || { echo "$W3" | grep -E "^RED" | head -6 | cut -c1-260; stop "!! [3/6] the S1204 walk on the new reader: $R3 - nothing installed"; };;
  *) echo "$W3" | tail -4 | cut -c1-220; stop "!! [3/6] the S1204 walk did not finish: $R3 - nothing installed";; esac
W4=$(cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 300 "$RPY" -u -W ignore -B "$K1207/walk_reader_s1207.py" "$KDIR/to" 2>&1); R4=$(echo "$W4" | tail -1)
case "$R4" in "WALK "*) a=${R4#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$REG7_MIN" ] || { echo "$W4" | grep -E "^RED" | head -6 | cut -c1-260; stop "!! [3/6] the S1207 walk on the new reader: $R4 - nothing installed"; };;
  *) echo "$W4" | tail -4 | cut -c1-220; stop "!! [3/6] the S1207 walk did not finish: $R4 - nothing installed";; esac
W5=$(cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 300 "$RPY" -u -W ignore -B "$K1210/walk_reader_s1210.py" "$KDIR/to" 2>&1); R5=$(echo "$W5" | tail -1)
case "$R5" in "WALK "*) a=${R5#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$REG10_MIN" ] || { echo "$W5" | grep -E "^RED" | head -6 | cut -c1-260; stop "!! [3/6] the S1210 walk on the new reader: $R5 - nothing installed"; };;
  *) echo "$W5" | tail -4 | cut -c1-220; stop "!! [3/6] the S1210 walk did not finish: $R5 - nothing installed";; esac
say "[3/6] the walk on made-up Labmate copies $R2; the control: $nred of 3 mutants red; on the new reader the S1210 walk $R5, the S1207 walk $R4, the S1204 walk $R3"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walks and the control green; NOTHING written"; exit 0; fi
PLACING=1
cp -p "$LAB/lab_reader.py" "$LAB/lab_reader.py.bak_S1211_$R_FROM" || restore "the backup"
{ cat "$KDIR/to/lab_reader.py" > "$LAB/.lab_reader.py.s1211" && chmod 700 "$LAB/.lab_reader.py.s1211" && mv -f "$LAB/.lab_reader.py.s1211" "$LAB/lab_reader.py"; } || restore "placing lab_reader.py"
[ "$(m5 "$LAB/lab_reader.py")" = "$(to_of labdata/lab_reader.py)" ] || restore "the read back of lab_reader.py"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
say "[4/6] lab_reader.py placed (backup .bak_S1211_$R_FROM), read back $(TZ=Asia/Kolkata date '+%H:%M IST')"
P5=$(cd "$LAB" && LAB_HOME="$LAB" TZ=Asia/Kolkata timeout 3000 "$RPY" -B "$LAB/lab_reader.py" run --wait 2>&1); rc=$?
echo "$P5" | grep -v "overflow record" | sed 's/^/   /' | cut -c1-300
[ $rc = 0 ] || restore "the reader pass ended $rc"
L5=$(PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 300 "$PY" -B "$KDIR/live_s1211.py" "$LAB/lab.db" 2>&1); rc=$?
echo "$L5" | sed 's/^/   /' | cut -c1-300
[ $rc = 0 ] || restore "the live check: $(echo "$L5" | tail -1 | cut -c1-160)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
R6=$(cd "$LAB" && LAB_HOME="$LAB" "$RPY" -B "$LAB/lab_reader.py" report 2>&1 | grep -F "(S1210)")
echo "$R6" | sed 's/^/   /' | cut -c1-300
say "[5/6] the clinic ID is taken in every form staff type it; re-filled once"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1211.sh"
