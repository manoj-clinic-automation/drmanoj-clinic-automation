#!/bin/bash
# =============================================================================
#  install_S1131_VEHICLE_PAPERS.sh · kit S1131 (06-Dec-2026, Scan App session 631) · V4b part 1 of S624_VEHICLES_RENEWALS_PLAN.
#   /root/assetapp/rm.py e3e22ff5 (S1126): each vehicle page's papers -- 'Open' for the paper kept with its Renewals row, 'Done ✓'
#   opening that row's form on the Renewals list. /root/assetapp/renewals_one.py ff3a02f1 (S1130): the Renewals page unfolds the row a
#   link names. No new table, no data step.
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1131kit && \cp -rp /root/deploy/repo/deploy_kits/S1131_VEHICLE_PAPERS /tmp/s1131kit && bash /tmp/s1131kit/install_S1131_VEHICLE_PAPERS.sh
#  (DRY=1 before bash: every gate, the walks, the control and the live shape; NOTHING written.)
# =============================================================================
set -u
KIT="S1131_VEHICLE_PAPERS"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; REPO="${REPO:-/root/deploy/repo}"
ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
ADB="${ADB:-$ROOT/assetapp/assets.db}"
FILES=("assetapp/rm.py e3e22ff5" "assetapp/renewals_one.py ff3a02f1")
READS=("assetapp/asset_register.py de3707e7" "assetapp/asset_machine.py 542e2649" "assetapp/sorting_desk.py ff415d21"
       "assetapp/clinic_papers.py f65085aa" "assetapp/batteries.py bb082b4c")
WALK_N="${WALK_N:-5}"; K7_N="${K7_N:-20}"; K6_N="${K6_N:-12}"; K4_N="${K4_N:-17}"; K0_N="${K0_N:-20}"; K1_N="${K1_N:-55}"; K2_N="${K2_N:-20}"; K3_N="${K3_N:-18}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1131_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
p8() { m5 "$1" | cut -c1-8; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
kf() { echo "$KDIR/$(basename "$1")"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
alog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$ASVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1131"; }
on_exit() { for e in "${FILES[@]}"; do rm -f "$(stg "${e%% *}")"; done; release_lock; rm -rf "${SCR:?}"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
apy() { (cd /tmp && TMPDIR="$SCR" TMPW="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 900 "$APY" -u -W ignore -B "$@" 2>&1); }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; f="$ROOT/$n"; b="$f.bak_S1131_${fr:0:8}"; [ -f "$b" ] && \cp -p "$b" "$f"; done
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
  && apy "$KDIR/make_s1131.py" "$SCR/from" "$SCR/rebuilt" >/dev/null || stop "!! [2/6] the rebuild from the box's own files failed - nothing installed"
for e in "${FILES[@]}"; do n="${e%% *}"; [ "$(m5 "$SCR/rebuilt/$(basename "$n")")" = "$(to_of "$n")" ] || stop "!! [2/6] the rebuild of $(basename "$n") on the box differs from the kit's - nothing installed"
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$(kf "$n")" || stop "!! [2/6] $(basename "$n") does not compile on $APY - nothing installed"; done
say "[2/6] rm.py and renewals_one.py at their FROM pins, rebuilt on the box = the kit's; asset_register / asset_machine / sorting_desk / clinic_papers / batteries at their pins"
lay() { mkdir -p "$SCR/to" "$SCR/k1" "$SCR/k3app" "$SCR/krm" "$SCR/k890" || return 1   # to: the kit's file · k3app: the app as it will be · k1/krm/k890: the other kits' walk files
  for e in "${FILES[@]}"; do \cp -p "$(kf "${e%% *}")" "$SCR/to/" || return 1; done
  for f in "$ROOT"/assetapp/*.py "$ROOT"/assetapp/*.js "$ROOT"/assetapp/*.json; do if [ -f "$f" ]; then \cp -p "$f" "$SCR/k3app/" || return 1; fi; done
  \cp -p "$SCR"/to/*.py "$SCR/k3app/" && \cp -p "$ROOT/assetapp/asset_register.py" "$ROOT/assetapp/sorting_desk.py" "$SCR/to/rm.py" "$ROOT/assetapp/clinic_papers.py" "$SCR/k1/" \
  && \cp -p "$SCR/to/rm.py" "$SCR/krm/" && \cp -p "$ROOT/assetapp/asset_register.py" "$SCR/to/renewals_one.py" "$SCR/k890/"; }
lay || stop "!! [3/6] could not lay out the walk - nothing installed"
W1=$(apy "$KDIR/walk_s1131_app.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$SCR/to" | tail -1)
[ "$W1" = "WALK: $WALK_N green, 0 red" ] || stop "!! [3/6] the walk: $W1 - nothing installed"
W2=$(apy "$KDIR/walk_s1131_app.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$SCR/to" | tail -1)
[ "$W2" = "$W1" ] || stop "!! [3/6] the walk a second time: $W2 - nothing installed"
W0=$(apy "$KDIR/walk_s1131_app.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$SCR/from" --expect-red | tail -1)
case "$W0" in "CONTROL: "*" went red as they must") ;; *) stop "!! [3/6] the control on the live file: $W0 - nothing installed";; esac
K9=$(apy "$REPO/deploy_kits/S890_RENEWALS_ONE_LIST/walk_s890_app.py" --live "$SCR/k3app" --shared "$ROOT/shared" --files "$SCR/k890")
K9R=$(echo "$K9" | grep '^RED' | cut -c1-9 | tr -d ' '); K9=$(echo "$K9" | tail -1)
# S890's own B4 looks for the words 'Mark renewed' on the page -- V4a replaces them with Done ✓ (his mock-up): that ONE red, and no other, is right
[ "$K9" = "WALK S890 APP: 27 green, 1 red" ] && [ "$K9R" = "REDB4" ] || stop "!! [3/6] S890's own walk on the new file: $K9 ($K9R) - nothing installed"
K7=$(apy "$REPO/deploy_kits/S1130_RENEWAL_DONE/walk_s1130_app.py" --live "$SCR/k3app" --shared "$ROOT/shared" --files "$SCR/to" | tail -1)
[ "$K7" = "WALK: $K7_N green, 0 red" ] || stop "!! [3/6] S1130's own walk on the new files: $K7 - nothing installed"
K6=$(apy "$REPO/deploy_kits/S1126_TRACKER_DOOR/walk_s1126_app.py" --live "$SCR/k3app" --shared "$ROOT/shared" --files "$SCR/krm" | tail -1)
[ "$K6" = "WALK: $K6_N green, 0 red" ] || stop "!! [3/6] S1126's own walk on the new file: $K6 - nothing installed"
K4=$(apy "$REPO/deploy_kits/S1124_VEHICLE_STAFF_SCREEN/walk_s1124_app.py" --live "$SCR/k3app" --shared "$ROOT/shared" --files "$SCR/krm" | tail -1)
[ "$K4" = "WALK: $K4_N green, 0 red" ] || stop "!! [3/6] S1124's own walk on the new files: $K4 - nothing installed"
K0=$(apy "$REPO/deploy_kits/S1120_VEHICLES_CORE/walk_s1120_app.py" --live "$SCR/k3app" --shared "$ROOT/shared" --files "$SCR/krm" | tail -1)
[ "$K0" = "WALK: $K0_N green, 0 red" ] || stop "!! [3/6] S1120's own walk on the new files: $K0 - nothing installed"
K1=$(apy "$REPO/deploy_kits/S1059_RM_CORE/walk_s1059_app.py" --live "$SCR/k3app" --shared "$ROOT/shared" --files "$SCR/k1" | tail -1)
[ "$K1" = "WALK: $K1_N green, 0 red" ] || stop "!! [3/6] S1059's own walk on the new files: $K1 - nothing installed"
K2=$(apy "$REPO/deploy_kits/S1068_RM_UPKEEP/walk_s1068_app.py" --live "$SCR/k3app" --shared "$ROOT/shared" --files "$SCR/krm" | tail -1)
[ "$K2" = "WALK: $K2_N green, 0 red" ] || stop "!! [3/6] S1068's own walk on the new files: $K2 - nothing installed"
K3=$(apy "$REPO/deploy_kits/S1077_FUEL_PAGE/walk_s1077_app.py" --live "$SCR/k3app" --shared "$ROOT/shared" --files "$SCR/krm" | tail -1)
[ "$K3" = "WALK: $K3_N green, 0 red" ] || stop "!! [3/6] S1077's own walk on the new files: $K3 - nothing installed"
L1=$(apy "$KDIR/live_s1131.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$SCR/to" --db "$ADB" | tail -1)
case "$L1" in "LIVE: "*) ;; *) stop "!! [3/6] the live shape: $L1 - nothing installed";; esac
say "[3/6] the walk on the real scan app: $W1, twice; the control on the live file: $W0"
say "      S1130 $K7; S890 $K9 (B4 only: the words 'Mark renewed', now Done ✓); S1126 $K6; S1124 $K4; S1120 $K0; S1059 $K1; S1068 $K2; S1077 $K3"
say "      the live shape (a copy of the live database): ${L1#LIVE: }"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walks, the control and the live shape green; NOTHING written"; exit 0; fi
a0=$(hz "$A_PORT" /healthz); [ "$a0" = 200 ] || stop "!! [4/6] before the install scan app healthz $a0 - nothing installed"
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; b="$ROOT/$n.bak_S1131_${fr:0:8}"
  { \cp -p "$ROOT/$n" "$b" && [ "$(p8 "$b")" = "${fr:0:8}" ]; } || stop "!! [4/6] could not write the backup of $n - nothing placed"; done
DBB="$ADB.bak_S1131_$STAMP"
apy -c "
import sqlite3, sys
s = sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True, timeout=30); d = sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()
print('ok')" "$ADB" "$DBB" | grep -qx ok || stop "!! [4/6] could not back up the database - nothing placed"
for e in "${FILES[@]}"; do n="${e%% *}"; S="$(stg "$n")"; f="$ROOT/$n"
  { cat "$(kf "$n")" > "$S" && chmod --reference="$f" "$S" 2>/dev/null; chown --reference="$f" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
for e in "${FILES[@]}"; do n="${e%% *}"; mv -f "$(stg "$n")" "$ROOT/$n" || restore "the rename of $n"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
EN=$(cd "$ROOT/assetapp" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$APY" -W ignore -B "$ROOT/assetapp/renewals_one.py" --ensure "$ADB" 2>&1 | tail -1)
case "$EN" in "renewals_one S890: tables ready"*renewal_paper*) ;; *) restore "the Renewals tables: $EN";; esac
T0=$(date +%s); "$SYSTEMCTL" restart "$ASVC" || restore "the restart of $ASVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
# only the NEW server's lines (after its last "Starting gunicorn"): the old master's own shutdown logging can print a traceback (F, S1068)
sleep "${NAP:-3}"; bad=$(alog | awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' | grep -iE "NOT mounted|Traceback|renewals_one|SyntaxWarning|S1131" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
PLACING=0
say "[4/6] rm.py and renewals_one.py placed and read back; $ASVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c2, the log clean"
say "[5/6] no data step"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). A vehicle: https://followup.dr-manoj.in/scanapp/rm/vehicles/scooty"
say "      Backups: rm.py.bak_S1131_e3e22ff5 . renewals_one.py.bak_S1131_ff3a02f1; the database $(basename "$DBB"). Undo: bash $KDIR/undo_s1131.sh"
