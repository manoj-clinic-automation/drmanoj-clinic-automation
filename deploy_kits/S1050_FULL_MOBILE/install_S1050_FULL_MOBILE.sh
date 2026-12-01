#!/bin/bash
# =============================================================================
#  install_S1050_FULL_MOBILE.sh · kit S1050 (01-Dec-2026, the parent's session 588) -- his 17:53 IST: "full mobile numbers reach the
#  server, as the follow-up tracker now lives on the server itself". The tracker's patient workbook sent only a fingerprint and the
#  last four (a rule from before his 31-Aug ruling, D356); finance_patient_sync.py already stores a 'mobile' column in patient_ref.
#   /root/followup_tracker/push_patient_join.py  7d3d9ef3 : the full ten-digit mobile in a 'mobile' column (four exact edits)
#  + after placing: the patient workbook pushed once now and the server's own sync run once, so the cards show full numbers today.
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1050kit && \cp -rp /root/deploy/repo/deploy_kits/S1050_FULL_MOBILE /tmp/s1050kit && bash /tmp/s1050kit/install_S1050_FULL_MOBILE.sh
#  (DRY=1 before bash: every gate and the walk + control on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S1050_FULL_MOBILE"
KDIR="$(cd "$(dirname "$0")" && pwd)"
VPY="${VPY:-/root/wa/venv/bin/python3}"; TPY="${TPY:-/root/followup_tracker/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; DBF="${DBF:-/root/finance/finance.db}"
N="followup_tracker/push_patient_join.py"; FR="7d3d9ef331c8cf371e27d09a858d0e31"
WALK_MIN="${WALK_MIN:-8}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1050_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
TO="$(awk -v f="$N" '$2==f{print $1}' "$KDIR/TO_PINS.md5")"
say() { echo "$@"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$ROOT/followup_tracker/.push_patient_join.py.s1050"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
py() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 300 "$VPY" -u -W ignore -B "$@" 2>&1); }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  B="$ROOT/$N.bak_S1050_${FR:0:8}"; [ -f "$B" ] && \cp -p "$B" "$ROOT/$N"
  say "   $N $(m5 "$ROOT/$N" | cut -c1-8) (expected ${FR:0:8}). Nothing was pushed. Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
walkok() { local r; r=$(echo "$1" | tail -1); case "$r" in "RESULT "*" GREEN") a=${r#RESULT }; a=${a% GREEN}; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$2" ];; *) false;; esac; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ -n "$TO" ] && [ "$(m5 "$KDIR/to/push_patient_join.py")" = "$TO" ] || { say "!! [1/6] the kit's file is not at its TO pin - nothing installed"; exit 1; }
if [ "$(m5 "$ROOT/$N")" = "$TO" ]; then say "$KIT: ALREADY INSTALLED - push_patient_join.py is at the new version."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
[ "$(m5 "$ROOT/$N")" = "$FR" ] || stop "!! [2/6] $ROOT/$N is $(m5 "$ROOT/$N" | cut -c1-8), expected ${FR:0:8} - changed after this kit was built. STOP, nothing installed. Tell Claude."
for f in to/push_patient_join.py walk_s1050.py make_s1050.py; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$VPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $VPY - nothing installed"; done
say "[2/6] push_patient_join.py at its FROM pin; the kit compiles"
mkdir -p "$SCR/old" "$SCR/new" "$SCR/oldt" || stop "!! [3/6] cannot make the scratch folders - nothing installed"
\cp -p "$ROOT/$N" "$SCR/old/" || stop "!! [3/6] could not copy the live file - nothing installed"
MK=$(py "$KDIR/make_s1050.py" "$SCR/old" "$SCR/remade") || { echo "$MK" | tail -2; stop "!! [3/6] make_s1050.py refused the live file - nothing installed"; }
[ "$(m5 "$SCR/remade/push_patient_join.py")" = "$TO" ] || stop "!! [3/6] remade from the live bytes is not the kit's file - nothing installed"
\cp -p "$ROOT"/followup_tracker/*.py "$SCR/new/" && \cp -p "$ROOT"/followup_tracker/*.py "$SCR/oldt/" && \cp -p "$KDIR/to/push_patient_join.py" "$SCR/new/" || stop "!! [3/6] could not copy the code - nothing installed"
if [ -n "${DBCOPY_CMD:-}" ]; then $DBCOPY_CMD "$SCR/copy.db"; else (cd /tmp && "$VPY" -B -c "import sqlite3,sys;s=sqlite3.connect('file:'+sys.argv[1]+'?mode=ro',uri=True);d=sqlite3.connect(sys.argv[2]);s.backup(d);d.close();s.close()" "$DBF" "$SCR/copy.db"); fi
[ -s "$SCR/copy.db" ] || stop "!! [3/6] could not copy the database - nothing installed"
chmod 600 "$SCR/copy.db"; \cp -p "$SCR/copy.db" "$SCR/copy2.db"; \cp -p "$SCR/copy.db" "$SCR/copy0.db"
W1=$(py "$KDIR/walk_s1050.py" "$SCR/new" "$ROOT/finance" "$SCR/copy.db" "$SCR/t1"); R1=$(echo "$W1" | tail -1)
walkok "$W1" "$WALK_MIN" || { echo "$W1" | grep -E "^FAIL|Error" | head -6 | cut -c1-200; stop "!! [3/6] the walk: $R1 - nothing installed"; }
W2=$(py "$KDIR/walk_s1050.py" "$SCR/new" "$ROOT/finance" "$SCR/copy2.db" "$SCR/t2"); [ "$(echo "$W2" | tail -1)" = "$R1" ] || stop "!! [3/6] the walk a second time: $(echo "$W2" | tail -1) - nothing installed"
W0=$(py "$KDIR/walk_s1050.py" "$SCR/oldt" "$ROOT/finance" "$SCR/copy0.db" "$SCR/t0"); { walkok "$W0" 1 || ! echo "$W0" | grep -q "^FAIL M01"; } && stop "!! [3/6] the control on the live file did not go red at M01 - nothing installed"
rm -f "$SCR"/copy*.db
say "[3/6] remade from the live bytes = the kit; the walk on a copy of the database with made-up patients: $R1, twice; the control red at M01"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
B="$ROOT/$N.bak_S1050_${FR:0:8}"; { \cp -p "$ROOT/$N" "$B" && [ "$(m5 "$B")" = "$FR" ]; } || stop "!! [4/6] could not write the backup - nothing placed"
S="$ROOT/followup_tracker/.push_patient_join.py.s1050"
{ cat "$KDIR/to/push_patient_join.py" > "$S" && chmod --reference="$ROOT/$N" "$S" 2>/dev/null; chown --reference="$ROOT/$N" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$TO" ]; } || stop "!! [4/6] could not stage the file - nothing placed"
PLACING=1
mv -f "$S" "$ROOT/$N" || restore "the rename"
[ "$(m5 "$ROOT/$N")" = "$TO" ] || restore "the read back"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
ST=$(cd "$ROOT/followup_tracker" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 60 "$TPY" -W ignore -B push_patient_join.py --selftest 2>&1 | tail -1)
case "$ST" in "selftest: "*" 0 failed") ;; *) restore "the script's selftest on the tracker's own python: $ST";; esac
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
PLACING=0
say "[4/6] push_patient_join.py placed and read back; its selftest on the tracker's python: ${ST#selftest: }"
# [5/6] once now, so the cards show full numbers today (the tracker's own pass and the hourly sync carry it from here on).
if [ -e "$ROOT/finance/_off/ALL_OFF" ] || [ -e "$ROOT/followup_tracker/OFF" ]; then
  say "[5/6] the tracker is switched off -- nothing pushed now; its next pass after it is on sends the full numbers"
elif [ -n "${PUSH_CMD:-}" ]; then say "[5/6] $($PUSH_CMD)"
else
  PU=$(cd "$ROOT/followup_tracker" && TZ=Asia/Kolkata PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 240 "$TPY" -W ignore -B -c "
import server_runner as S
ok, tail = S.patient_push_local()
print('PUSH', 'ok' if ok else 'NOT ok', (tail[-1] if tail else '')[:120])" 2>&1 | tail -1)
  SY=$(cd /tmp && timeout 240 "$VPY" -W ignore -B "$ROOT/finance/finance_patient_sync.py" 2>&1 | tail -1 | cut -c1-140)
  NM=$(cd /tmp && "$VPY" -B -c "import sqlite3,sys;c=sqlite3.connect('file:'+sys.argv[1]+'?mode=ro',uri=True);print(c.execute(\"SELECT COUNT(*) FROM patient_ref WHERE length(mobile)=10\").fetchone()[0])" "$DBF" 2>&1 | tail -1)
  say "[5/6] pushed now: $PU"
  say "      the server's sync: $SY"
  say "      patients with a full mobile on the server: $NM"
fi
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Backup: push_patient_join.py.bak_S1050_${FR:0:8}. Undo: bash $KDIR/undo_s1050.sh"
