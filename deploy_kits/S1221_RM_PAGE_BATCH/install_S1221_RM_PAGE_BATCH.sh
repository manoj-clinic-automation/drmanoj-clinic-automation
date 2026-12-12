#!/bin/bash
# =============================================================================
#  install_S1221_RM_PAGE_BATCH.sh · kit S1221 (12-Dec-2026, Scan App session 676) · the owner's 'Looks right' 22:41 IST 11-Dec on mock-up v3
#   https://claude.ai/artifact/Tu2kt6KQKyGKAzZFkLEKgR (boards 2 'the R&M page reworked' and 3 'Batch entry'; D1364) and his 'Go' 02:05 12-Dec.
#   /root/assetapp/rm.py 329848ce (S1223) -> the TO in TO_PINS.md5: /rm reworked -- one totals line, + Log a service / + Batch entry /
#   + Job with a bill / search, 'Needs attention' collapsed, machines by group collapsed with their history and '+ Log a service' inline,
#   four tiles; the page as it was at /rm?view=list. POST /rm/batch: several services at once, all or none. Nothing stored new.
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1221kit && \cp -rp /root/deploy/repo/deploy_kits/S1221_RM_PAGE_BATCH /tmp/s1221kit && bash /tmp/s1221kit/install_S1221_RM_PAGE_BATCH.sh
#  (DRY=1 before bash: every gate, the walks, the control and the live shape; NOTHING written.)
# =============================================================================
set -u
KIT="S1221_RM_PAGE_BATCH"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; REPO="${REPO:-/root/deploy/repo}"
ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
ADB="${ADB:-$ROOT/assetapp/assets.db}"
FILES=("assetapp/rm.py 329848ce")
READS=("assetapp/asset_register.py de3707e7" "assetapp/asset_machine.py 542e2649" "assetapp/sorting_desk.py fda55ebe" "assetapp/clinic_papers.py f65085aa"
       "assetapp/renewals_one.py 500176b9" "assetapp/batteries.py bb082b4c")
WALK_N="${WALK_N:-14}"
# the other kits' walks on the new files: name · walk · files folder · the exact last line · the ids that must be red (by design)
OTHERS=("S1223 S1223_RM_MACHINES_RIGHT/walk_s1223_app.py to WALK:_15_green,_0_red -"
        "S1222 S1222_RM_GROUPS_BY_NAME/walk_s1222_app.py to WALK:_7_green,_1_red G1"
        "S1220 S1220_RM_QUICK_LOG/walk_s1220_app.py to WALK:_13_green,_1_red Q5"
        "S1213 S1213_RM_TOP_BLOCK/walk_s1213_app.py to WALK:_15_green,_0_red -"
        "S1120 S1120_VEHICLES_CORE/walk_s1120_app.py to WALK:_18_green,_2_red J2,R2"
        "S1059 S1059_RM_CORE/walk_s1059_app.py k1 WALK:_53_green,_2_red U1,R4"
        "S1068 S1068_RM_UPKEEP/walk_s1068_app.py to WALK:_19_green,_1_red V2"
        "S1126 S1126_TRACKER_DOOR/walk_s1126_app.py to WALK:_12_green,_0_red -"
        "S1131 S1131_VEHICLE_PAPERS/walk_s1131_app.py full WALK:_5_green,_0_red -"
        "S1142 S1142_ADD_THE_PAPER/walk_s1142_app.py full WALK:_19_green,_0_red -"
        "S1077 S1077_FUEL_PAGE/walk_s1077_app.py to WALK:_17_green,_1_red P1"
        "S1124 S1124_VEHICLE_STAFF_SCREEN/walk_s1124_app.py to WALK:_14_green,_3_red O2,M3,X1"
        "S1150 S1150_RECEPTION_FUEL_DOORS/walk_s1150_app.py to WALK:_18_green,_0_red -"
        "S1151 S1151_FUEL_DAY_TABLE/walk_s1151_app.py to WALK:_11_green,_0_red -"
        "S1153 S1153_PETROL_AAJ_KAL/walk_s1153_app.py to WALK:_13_green,_0_red -")
# by design since S1213: S1120's J2 read the old 'Next service:' line (now in the block); S1124's M3 the old Hinglish lower-reading words;
# S1077 P1 and S1124 O2/X1 by design since S1150. By design since S1221: S1120 R2, S1059 U1/R4, S1068 V2 and S1220 Q5 read the old page's
# sections (Recurring upkeep, papers not yet a job, the Vehicles / + New job buttons) on /rm -- that page is now /rm?view=list; each of
# those walks pointed there goes fully green again (S676's evidence). S1222's G1 red by design since S1223.
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1221_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
p8() { m5 "$1" | cut -c1-8; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
kf() { echo "$KDIR/$(basename "$1")"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
alog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$ASVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1221"; }
on_exit() { for e in "${FILES[@]}"; do rm -f "$(stg "${e%% *}")"; done; release_lock; rm -rf "${SCR:?}"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
apy() { (cd /tmp && TMPDIR="$SCR" TMPW="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 900 "$APY" -u -W ignore -B "$@" 2>&1); }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; f="$ROOT/$n"; b="$f.bak_S1221_${fr:0:8}"; [ -f "$b" ] && \cp -p "$b" "$f"; done
  "$SYSTEMCTL" restart "$ASVC" || true
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; say "   $n $(p8 "$ROOT/$n") (expected ${fr:0:8})"; done
  say "   restarted: scan app $(wait200 "$A_PORT" /healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
ALL=1
for e in "${FILES[@]}"; do n="${e%% *}"; to="$(to_of "$n")"
  [ -n "$to" ] && [ "$(m5 "$(kf "$n")")" = "$to" ] || { say "!! [1/6] the kit's $(basename "$n") is not at its TO pin - nothing installed"; exit 1; }
  [ "$(m5 "$ROOT/$n")" = "$to" ] || ALL=0; done
if [ "$ALL" = 1 ]; then say "$KIT: ALREADY INSTALLED - every file is at the new version."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"
  [ "$(p8 "$ROOT/$n")" = "${fr:0:8}" ] || stop "!! [2/6] $ROOT/$n is $(p8 "$ROOT/$n"), expected ${fr:0:8} - changed after this kit was built. STOP, nothing installed. Tell Claude."; done
for r in "${READS[@]}"; do n="${r% *}"; p="${r#* }"; [ "$(p8 "$ROOT/$n")" = "$p" ] || stop "!! [2/6] $ROOT/$n is not at $p - STOP, nothing installed. Tell Claude."; done
mkdir -p "$SCR/from" "$SCR/rebuilt" && for e in "${FILES[@]}"; do \cp -p "$ROOT/${e%% *}" "$SCR/from/"; done \
  && apy "$KDIR/make_s1221.py" "$SCR/from" "$SCR/rebuilt" >/dev/null || stop "!! [2/6] the rebuild from the box's own files failed - nothing installed"
for e in "${FILES[@]}"; do n="${e%% *}"; [ "$(m5 "$SCR/rebuilt/$(basename "$n")")" = "$(to_of "$n")" ] || stop "!! [2/6] the rebuild of $(basename "$n") on the box differs from the kit's - nothing installed"
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$(kf "$n")" || stop "!! [2/6] $(basename "$n") does not compile on $APY - nothing installed"; done
say "[2/6] rm.py at its FROM pin, rebuilt on the box = the kit's; asset_register / asset_machine / sorting_desk / clinic_papers / renewals_one / batteries at their pins"
lay() { mkdir -p "$SCR/to" "$SCR/k1" "$SCR/full" "$SCR/k3app" || return 1     # to: the kit's rm.py · k3app: the app as it will be · k1 / full: walk files
  for e in "${FILES[@]}"; do \cp -p "$(kf "${e%% *}")" "$SCR/to/" || return 1; done
  for f in "$ROOT"/assetapp/*.py "$ROOT"/assetapp/*.js "$ROOT"/assetapp/*.json; do if [ -f "$f" ]; then \cp -p "$f" "$SCR/k3app/" || return 1; fi; done
  \cp -p "$SCR"/to/*.py "$SCR/k3app/" && \cp -p "$ROOT/assetapp/asset_register.py" "$ROOT/assetapp/sorting_desk.py" "$SCR/to/rm.py" "$ROOT/assetapp/clinic_papers.py" "$SCR/k1/" \
  && \cp -p "$SCR/to/rm.py" "$ROOT/assetapp/renewals_one.py" "$ROOT/assetapp/asset_register.py" "$ROOT/assetapp/sorting_desk.py" "$ROOT/assetapp/asset_machine.py" \
            "$ROOT/assetapp/clinic_papers.py" "$ROOT/assetapp/batteries.py" "$SCR/full/"; }
lay || stop "!! [3/6] could not lay out the walk - nothing installed"
W1=$(apy "$KDIR/walk_s1221_app.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$SCR/to" | tail -1)
[ "$W1" = "WALK: $WALK_N green, 0 red" ] || stop "!! [3/6] the walk: $W1 - nothing installed"
W2=$(apy "$KDIR/walk_s1221_app.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$SCR/to" | tail -1)
[ "$W2" = "$W1" ] || stop "!! [3/6] the walk a second time: $W2 - nothing installed"
W0=$(apy "$KDIR/walk_s1221_app.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$SCR/from" --expect-red | tail -1)
case "$W0" in "CONTROL: "*" went red as they must") ;; *) stop "!! [3/6] the control on the live file: $W0 - nothing installed";; esac
OK_OTHERS=""
for o in "${OTHERS[@]}"; do set -- $o; nm="$1"; wk="$2"; fd="$3"; want="${4//_/ }"; reds="$5"
  out=$(apy "$REPO/deploy_kits/$wk" --live "$SCR/k3app" --shared "$ROOT/shared" --files "$SCR/$fd")
  got=$(echo "$out" | tail -1); rid=$(echo "$out" | awk '/^RED /{print $2}' | paste -sd, -); [ -n "$rid" ] || rid="-"
  [ "$got" = "$want" ] && [ "$rid" = "$reds" ] || stop "!! [3/6] $nm's own walk on the new files: $got (red: $rid; expected $want, red $reds) - nothing installed"
  OK_OTHERS="$OK_OTHERS $nm ${want#WALK: }$([ "$reds" = - ] || echo " ($reds by design)") ."; done
L1=$(apy "$KDIR/live_s1221.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$SCR/to" --db "$ADB" | tail -1)
case "$L1" in "LIVE: "*) ;; *) stop "!! [3/6] the live shape: $L1 - nothing installed";; esac
say "[3/6] the walk on the real scan app: $W1, twice; the control on the live file: $W0"
say "      the other kits' walks on the new files:$OK_OTHERS"
say "      the live shape (a copy of the live database): ${L1#LIVE: }"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walks, the control and the live shape green; NOTHING written"; exit 0; fi
a0=$(hz "$A_PORT" /healthz); [ "$a0" = 200 ] || stop "!! [4/6] before the install scan app healthz $a0 - nothing installed"
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; b="$ROOT/$n.bak_S1221_${fr:0:8}"
  { \cp -p "$ROOT/$n" "$b" && [ "$(p8 "$b")" = "${fr:0:8}" ]; } || stop "!! [4/6] could not write the backup of $n - nothing placed"; done
DBB="$ADB.bak_S1221_$STAMP"
apy -c "
import sqlite3, sys
s = sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True, timeout=30); d = sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()
print('ok')" "$ADB" "$DBB" | grep -qx ok || stop "!! [4/6] could not back up the database - nothing placed"
for e in "${FILES[@]}"; do n="${e%% *}"; S="$(stg "$n")"; f="$ROOT/$n"
  { cat "$(kf "$n")" > "$S" && chmod --reference="$f" "$S" 2>/dev/null; chown --reference="$f" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
for e in "${FILES[@]}"; do n="${e%% *}"; mv -f "$(stg "$n")" "$ROOT/$n" || restore "the rename of $n"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
EN=$(cd "$ROOT/assetapp" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$APY" -W ignore -B "$ROOT/assetapp/rm.py" --ensure "$ADB" 2>&1 | tail -1)
case "$EN" in "rm S1059: tables ready"*rm_logrenewal*) ;; *) restore "the R&M tables: $EN";; esac
CO=$(apy -c "
import sqlite3, sys
c = sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True, timeout=30)
h = {r[1] for r in c.execute('PRAGMA table_info(rm_job)')}
print('cols ok' if {'works', 'parts_rs', 'service_rs', 'slip_file', 'quick'} <= h else 'cols missing')" "$ADB" | tail -1)
[ "$CO" = "cols ok" ] || restore "rm_job's five new columns: $CO"
T0=$(date +%s); "$SYSTEMCTL" restart "$ASVC" || restore "the restart of $ASVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
# only the NEW server's lines (after its last "Starting gunicorn"): the old master's own shutdown logging can print a traceback (F, S1068)
sleep "${NAP:-3}"; bad=$(alog | awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' | grep -iE "NOT mounted|NOT opened|Traceback|S1221" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
PLACING=0
say "[4/6] rm.py placed and read back; $ASVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c2, the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && { PLACING=1; restore "rehearsal: a forced red at [5/6]"; }
say "[5/6] no data to move: the page reads the jobs and service logs as they are"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). The R&M page reworked (the old one under 'The list view'):"
say "      https://followup.dr-manoj.in/scanapp/rm"
say "      Backup: rm.py.bak_S1221_329848ce; the database $(basename "$DBB"). Undo: bash $KDIR/undo_s1221.sh"
