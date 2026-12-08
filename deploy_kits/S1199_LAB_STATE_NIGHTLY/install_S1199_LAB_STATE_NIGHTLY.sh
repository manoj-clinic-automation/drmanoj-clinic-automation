#!/bin/bash
# =============================================================================
#  install_S1199_LAB_STATE_NIGHTLY.sh . kit S1199 (08-Dec-2026, NK Pathology session 661) . plan s5 / K3's go-live gate
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1199kit && \cp -rp /root/deploy/repo/deploy_kits/S1199_LAB_STATE_NIGHTLY /tmp/s1199kit && bash /tmp/s1199kit/install_S1199_LAB_STATE_NIGHTLY.sh
#  (DRY=1 before bash: every gate; nothing written.)   Undo (after 02:30 IST): bash /tmp/s1199kit/undo_s1199.sh
#
#  THE GAP: the lab's server record -- the staff's answers and discharge stamp numbers (S1198, live 20:38 today), the
#  admissions and payments loaded once from the discharge workbook (S1193) -- is in no backup. lab.db whole is not added:
#  Labmate's own tables in it are rebuilt from Labmate's copies, and the nightly's size guard is 64 MB.
#   NK's: NEW /root/labdata/lab_state_export.py + crontab "# S1199_LAB_STATE" 01:40 IST -> /root/labdata/state/lab_state.db
#         (the server-record tables only, online-backup copy, integrity-checked, swapped in atomically); run once now.
#   THE PARENT'S (PLANNED planned_S661_k3): /root/state_backup/clinic_state_backup.py 2edb6793 + ONE SRC_FILES line for
#         that file, at the end (S861's pattern); then the backup's own preflight -- every source, the encryption round
#         trip, Drive, nothing shipped -- must show lab_state.db taken and sound, else the old file goes back.
#   THE DRILL: NEW /root/labdata/drill_s1199.sh + a one-shot crontab "# S1199_DRILL" 03:20 IST 09-Dec (removes itself):
#         verify_restore_state.py --keep on the 01:50 bundle, lab_state.db inside checked; verdict in
#         /root/labdata/state/drill_S1199.txt. No service to restart.
# =============================================================================
set -u
KIT="S1199_LAB_STATE_NIGHTLY"
KDIR="$(cd "$(dirname "$0")" && pwd)"
VPY="${VPY:-/root/wa/venv/bin/python3}"; PY="${PY:-/usr/bin/python3}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; CRONTAB="${CRONTAB:-crontab}"
BK="${BK:-/root/s1199_backup}"; SB="${SB:-/root/state_backup}"; LAB="${LAB:-/root/labdata}"
F="$SB/clinic_state_backup.py"; EXP="$LAB/lab_state_export.py"; DRL="$LAB/drill_s1199.sh"; OUTDB="$LAB/state/lab_state.db"
FROM=2edb67931062e1533cfdad2720dd687b
TO=$(awk '$2=="state_backup/clinic_state_backup.py"{print $1}' "$KDIR/TO_PINS.md5")
ETO=$(awk '$2=="labdata/lab_state_export.py"{print $1}' "$KDIR/TO_PINS.md5")
DTO=$(awk '$2=="labdata/drill_s1199.sh"{print $1}' "$KDIR/TO_PINS.md5")
T1="# S1199_LAB_STATE"; T2="# S1199_DRILL"
CL1="40 1 * * * [ -e $LAB/_off/STATE_OFF ] || TZ=Asia/Kolkata $PY -B $EXP run >> $LAB/state/export.log 2>&1 $T1"
CL2="20 3 9 12 * bash $DRL > /dev/null 2>&1 $T2"
W=""; HAVE_LOCK=0; NOW=""
m5() { md5sum "$1" 2>/dev/null | cut -c1-32; }
cn() { "$CRONTAB" -l 2>/dev/null | grep -c -F -- "$1"; }
on_exit() { [ -n "$W" ] && rm -rf "$W"; [ "$HAVE_LOCK" = 1 ] && rm -rf "$LOCK"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { echo "!! STOPPED: $1"; echo "   ${2:-Nothing was changed.} Send a photo of this screen to Claude."; exit 1; }
back_all() { echo "   putting everything back:"; BK="$BK" SB="$SB" LAB="$LAB" CRONTAB="$CRONTAB" bash "$KDIR/undo_s1199.sh" 2>&1 | sed 's/^/     /'; }
echo "== $KIT =="
cd "$KDIR" || stop "kit folder not found"
md5sum -c SUMS.md5 --quiet >/dev/null 2>&1 || stop "the kit's files do not match SUMS.md5"
[ "$(head -1 KIT_ID.txt | tr -d '\r')" = "$KIT" ] || stop "KIT_ID.txt names another kit"
[ "$(m5 to/clinic_state_backup.py)" = "$TO" ] && [ "$(m5 to/lab_state_export.py)" = "$ETO" ] && [ "$(m5 to/drill_s1199.sh)" = "$DTO" ] || stop "the kit's files are not at their TO pins"
echo "1. kit files: all match SUMS.md5 and their pins"
NOW=$(m5 "$F")
if [ "$NOW" = "$TO" ] && [ "$(m5 "$EXP")" = "$ETO" ] && [ "$(cn "$T1")" = 1 ]; then echo "-- ALREADY INSTALLED"; exit 0; fi
[ "$NOW" = "$FROM" ] || stop "clinic_state_backup.py is not the file this kit was built on (${NOW:0:8}, expected ${FROM:0:8})"
[ -e "$EXP" ] && stop "$EXP already exists (not this kit's)"
[ -s "$LAB/lab.db" ] || stop "$LAB/lab.db is not there"
[ -x "$VPY" ] || stop "$VPY is not there"
[ -s "$SB/verify_restore_state.py" ] || stop "the restore verifier $SB/verify_restore_state.py is not there (the drill needs it)"
"$CRONTAB" -l > /dev/null 2>&1 || stop "root's crontab could not be read"
[ "$(cn "$T1")" = 0 ] && [ "$(cn "$T2")" = 0 ] || stop "a line $T1 / $T2 is in the crontab already"
H=$(TZ=Asia/Kolkata date +%H%M); [ "$H" -ge 0130 ] && [ "$H" -lt 0300 ] && stop "the nightly backups run 01:30-03:00 IST -- run the line after 03:00"
echo "2. the live clinic_state_backup.py is ${FROM:0:8}; lab.db there; the crontab read; outside the night's backup hours"
W=$(mktemp -d /tmp/s1199w.XXXX) || stop "no scratch folder could be made in /tmp"; chmod 700 "$W"; \cp -f "$F" "$W/live.py"
R=$(cd "$W" && TMPDIR="$W" "$VPY" -B "$KDIR/walk_s1199.py" "$W/live.py" "$KDIR/to/clinic_state_backup.py" 2>&1 | tail -1)
[ "$R" = "WALK OK 17/17" ] || stop "the backup walk is not green ($R)"
R0=$(cd "$W" && TMPDIR="$W" "$VPY" -B "$KDIR/walk_s1199.py" "$W/live.py" "$W/live.py" 2>&1 | tail -1)
case "$R0" in "WALK RED"*) ;; *) stop "the backup walk's control did not go red ($R0)";; esac
E=$(cd "$W" && TMPDIR="$W" "$PY" -B "$KDIR/walk_export_s1199.py" "$KDIR/to" 2>&1 | tail -1)
[ "$E" = "WALK 11/11" ] || stop "the export walk is not green ($E)"
nred=0; for m in keep must check; do e=$(cd "$W" && TMPDIR="$W" "$PY" -B "$KDIR/walk_export_s1199.py" "$KDIR/to" $m 2>&1 | tail -1); [ "$e" != "WALK 11/11" ] && nred=$((nred+1)); done
[ "$nred" = 3 ] || stop "the export walk's control: only $nred of 3 mutants red"
echo "3. the walks (made-up files only): the backup line $R (control red); the export $E (control 3 of 3 red)"
[ "${DRY:-0}" = 1 ] && { echo "DRY=1: every gate green; nothing written."; exit 0; }
mkdir "$LOCK" 2>/dev/null || stop "another install is running (lock $LOCK). Wait 5 minutes and run the line again"
HAVE_LOCK=1; echo "$KIT $$ $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"
mkdir -p "$BK" "$LAB/state"; chmod 700 "$BK" "$LAB/state"
\cp -fp "$F" "$BK/clinic_state_backup.py.bak_S1199_$NOW" && [ "$(m5 "$BK/clinic_state_backup.py.bak_S1199_$NOW")" = "$FROM" ] || stop "could not keep a backup of clinic_state_backup.py"
chmod 600 "$BK"/*
\cp -f to/lab_state_export.py "$EXP" && chmod 700 "$EXP" && [ "$(m5 "$EXP")" = "$ETO" ] || { back_all; stop "lab_state_export.py did not land" "Put back."; }
\cp -f to/drill_s1199.sh "$DRL" && chmod 700 "$DRL" && [ "$(m5 "$DRL")" = "$DTO" ] || { back_all; stop "drill_s1199.sh did not land" "Put back."; }
X=$(LAB_HOME="$LAB" LAB_DB="$LAB/lab.db" TZ=Asia/Kolkata "$PY" -B "$EXP" run 2>&1); xr=$?
echo "4. lab_state_export.py placed and run once: $(echo "$X" | tail -1 | cut -c21-260)"
[ "$xr" = 0 ] && [ -s "$OUTDB" ] || { back_all; stop "the first export did not make $OUTDB" "Put back."; }
{ "$CRONTAB" -l 2>/dev/null; echo "$CL1"; echo "$CL2"; } > "$W/cron.new" && "$CRONTAB" - < "$W/cron.new" && [ "$(cn "$T1")" = 1 ] && [ "$(cn "$T2")" = 1 ] || { back_all; stop "the crontab lines" "Put back."; }
echo "   crontab: $T1 at 01:40 IST nightly . $T2 once, 03:20 IST 09-Dec"
\cp -f to/clinic_state_backup.py "$F"
[ "$(m5 "$F")" = "$TO" ] || { back_all; stop "clinic_state_backup.py did not land byte-exact" "Put back."; }
echo "5. placed clinic_state_backup.py ${FROM:0:8} -> ${TO:0:8}; the backup's own preflight (every source, the encryption round trip, Drive -- nothing shipped):"
timeout 900 "$VPY" "$F" preflight > "$W/pre.txt" 2>&1; PF=$?
grep -E "would include|WARNING: source not present|FATAL|round trip|last success" "$W/pre.txt" | sed 's/^\[[^]]*\] /    /' | head -8
[ "$PF" = 0 ] || { back_all; stop "the backup's preflight did not pass (exit $PF)" "Everything put back; tonight's backup runs as before."; }
grep -q "skipping lab_state.db" "$W/pre.txt" && { back_all; stop "the preflight skips lab_state.db as over the size guard" "Put back."; }
grep -q "source not present: $OUTDB" "$W/pre.txt" && { back_all; stop "the preflight did not find $OUTDB" "Put back."; }
grep -q "database: lab_state.db integrity_check -> ok" "$W/pre.txt" || { back_all; stop "the preflight does not show lab_state.db taken and sound" "Put back."; }
[ "${REHEARSE_RED_AT:-}" = 5 ] && { back_all; stop "rehearsal: a forced red at 5" "Put back."; }
echo "   preflight passed -- lab_state.db taken and sound"
echo ""
echo "6. $KIT: DONE $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). From tonight 01:40 the lab's server record is copied; 01:50 it is in the encrypted nightly; 03:20 the drill restores it from Drive and writes its verdict. Nothing on any page changes."
