#!/bin/bash
# =============================================================================
#  install_S1142_ADD_THE_PAPER.sh · kit S1142 (06-Dec-2026, Scan App session 639) · his words 17:21-17:32 + mock-up v2 ("build it" 17:47).
#   Add the paper: the paper he holds kept with its Renewals row WITHOUT closing it -- on every row of /renewals and on each vehicle
#   page's paper row; its Valid till filled from the row, correctable (kept in the new table renewal_fix). Add it here: a vehicle paper
#   not on the list put on it from the vehicle's page. /root/assetapp/renewals_one.py 0fd49a34 (S1141) + /root/assetapp/rm.py fabfa286
#   (S1131). No data step; the new table is made by the app at its restart.
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1142kit && \cp -rp /root/deploy/repo/deploy_kits/S1142_ADD_THE_PAPER /tmp/s1142kit && bash /tmp/s1142kit/install_S1142_ADD_THE_PAPER.sh
#  (DRY=1 before bash: every gate, the walks, the control and the live shape; NOTHING written.)
# =============================================================================
set -u
KIT="S1142_ADD_THE_PAPER"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; REPO="${REPO:-/root/deploy/repo}"
ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
ADB="${ADB:-$ROOT/assetapp/assets.db}"
FILES=("assetapp/renewals_one.py 0fd49a34" "assetapp/rm.py fabfa286")
READS=("assetapp/sorting_desk.py fda55ebe" "assetapp/asset_register.py de3707e7" "assetapp/procroom.py 4a45254d" "assetapp/clinic_papers.py f65085aa"
       "assetapp/asset_machine.py 542e2649" "assetapp/batteries.py bb082b4c" "assetapp/claude_reader.py fea4045f" "shared/scan_checks_s441.py eb6ca742")
OTHERS=("S1130_RENEWAL_DONE/walk_s1130_app.py" "S1131_VEHICLE_PAPERS/walk_s1131_app.py" "S890_RENEWALS_ONE_LIST/walk_s890_app.py"
        "S1140_DESK_RENEWAL_LINE/walk_s1140_app.py" "S1141_RENEWAL_MAIL_TABLE/walk_s1141_app.py" "S1120_VEHICLES_CORE/walk_s1120_app.py"
        "S1124_VEHICLE_STAFF_SCREEN/walk_s1124_app.py" "S1126_TRACKER_DOOR/walk_s1126_app.py")
WALK_N="${WALK_N:-19}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1142_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
p8() { m5 "$1" | cut -c1-8; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
kf() { echo "$KDIR/$(basename "$1")"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
alog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$ASVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1142"; }
on_exit() { for e in "${FILES[@]}"; do rm -f "$(stg "${e%% *}")"; done; release_lock; rm -rf "${SCR:?}"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
apy() { (cd /tmp && TMPDIR="$SCR" TMPW="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 900 "$APY" -u -W ignore -B "$@" 2>&1); }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; f="$ROOT/$n"; b="$f.bak_S1142_${fr:0:8}"; [ -f "$b" ] && \cp -p "$b" "$f"; done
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
  && apy "$KDIR/make_s1142.py" "$SCR/from" "$SCR/rebuilt" >/dev/null || stop "!! [2/6] the rebuild from the box's own files failed - nothing installed"
for e in "${FILES[@]}"; do n="${e%% *}"; [ "$(m5 "$SCR/rebuilt/$(basename "$n")")" = "$(to_of "$n")" ] || stop "!! [2/6] the rebuild of $(basename "$n") on the box differs from the kit's - nothing installed"
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$(kf "$n")" || stop "!! [2/6] $(basename "$n") does not compile on $APY - nothing installed"; done
say "[2/6] renewals_one.py and rm.py at their FROM pins, rebuilt on the box = the kit's; the eight files they live with at their pins"
lay() { mkdir -p "$SCR/to" "$SCR/k3app" "$SCR/fkfrom" "$SCR/fkto" || return 1     # to: the kit's files · k3app: the app as it will be · fk*: the other walks' files
  for e in "${FILES[@]}"; do \cp -p "$(kf "${e%% *}")" "$SCR/to/" || return 1; done
  for f in "$ROOT"/assetapp/*.py "$ROOT"/assetapp/*.js "$ROOT"/assetapp/*.json; do if [ -f "$f" ]; then \cp -p "$f" "$SCR/k3app/" || return 1; fi; done
  \cp -p "$SCR"/to/*.py "$SCR/k3app/" || return 1
  for x in asset_register rm clinic_papers asset_machine batteries sorting_desk renewals_one; do \cp -p "$ROOT/assetapp/$x.py" "$SCR/fkfrom/" && \cp -p "$SCR/k3app/$x.py" "$SCR/fkto/" || return 1; done
  \cp -p "$ROOT/shared/scan_checks_s441.py" "$SCR/fkfrom/" && \cp -p "$ROOT/shared/scan_checks_s441.py" "$SCR/fkto/"; }
lay || stop "!! [3/6] could not lay out the walk - nothing installed"
W1=$(apy "$KDIR/walk_s1142_app.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$SCR/to" | tail -1)
[ "$W1" = "WALK: $WALK_N green, 0 red" ] || stop "!! [3/6] the walk: $W1 - nothing installed"
W2=$(apy "$KDIR/walk_s1142_app.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$SCR/to" | tail -1)
[ "$W2" = "$W1" ] || stop "!! [3/6] the walk a second time: $W2 - nothing installed"
W0=$(apy "$KDIR/walk_s1142_app.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$SCR/from" --expect-red | tail -1)
case "$W0" in "CONTROL: "*" went red as they must") ;; *) stop "!! [3/6] the control on the live files: $W0 - nothing installed";; esac
OK=""
for w in "${OTHERS[@]}"; do
  [ -f "$REPO/deploy_kits/$w" ] || stop "!! [3/6] the walk $w is not in the repository - nothing installed"
  a=$(apy "$REPO/deploy_kits/$w" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$SCR/fkfrom" | tail -1)
  b=$(apy "$REPO/deploy_kits/$w" --live "$SCR/k3app" --shared "$ROOT/shared" --files "$SCR/fkto" | tail -1)
  case "$a" in *WALK*) ;; *) stop "!! [3/6] $(basename "$w") on today's files did not finish: ${a:0:120} - nothing installed";; esac
  [ "$a" = "$b" ] || stop "!! [3/6] $(basename "$w"): today '$a', with the kit '$b' - nothing installed"
  OK="$OK $(basename "$w" .py | sed 's/^walk_//') ${a##*: }."; done
L1=$(apy "$KDIR/live_s1142.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$SCR/to" --db "$ADB" | tail -1)
case "$L1" in "LIVE: "*) ;; *) stop "!! [3/6] the live shape: $L1 - nothing installed";; esac
say "[3/6] the walk on the real scan app: $W1, twice; the control on the live files: $W0"
say "      the other kits' walks, today = with the kit:$OK"
say "      the live shape (a copy of the live database): ${L1#LIVE: }"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walks, the control and the live shape green; NOTHING written"; exit 0; fi
a0=$(hz "$A_PORT" /healthz); [ "$a0" = 200 ] || stop "!! [4/6] before the install scan app healthz $a0 - nothing installed"
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; b="$ROOT/$n.bak_S1142_${fr:0:8}"
  { \cp -p "$ROOT/$n" "$b" && [ "$(p8 "$b")" = "${fr:0:8}" ]; } || stop "!! [4/6] could not write the backup of $n - nothing placed"; done
DBB="$ADB.bak_S1142_$STAMP"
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
case "$EN" in "renewals_one S890: tables ready"*renewal_fix*) ;; *) restore "the Renewals table: $EN";; esac
T0=$(date +%s); "$SYSTEMCTL" restart "$ASVC" || restore "the restart of $ASVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
# only the NEW server's lines (after its last "Starting gunicorn"): the old master's own shutdown logging can print a traceback (F, S1068)
sleep "${NAP:-3}"; bad=$(alog | awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' | grep -iE "NOT mounted|Traceback|renewals_one|S1142" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
PLACING=0
say "[4/6] renewals_one.py and rm.py placed and read back; $ASVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c2, the log clean"
TB=$(apy -c "import sqlite3,sys;d=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True);print(d.execute(\"select count(*) from sqlite_master where name='renewal_fix'\").fetchone()[0])" "$ADB" | tail -1)
[ "$TB" = 1 ] || restore "the table renewal_fix was not made at the restart"
say "[5/6] no data step; the table renewal_fix made by the app; no paper, no row changed"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). The list: https://followup.dr-manoj.in/scanapp/renewals . a vehicle: https://followup.dr-manoj.in/scanapp/rm/vehicles/vento"
say "      Backup: renewals_one.py.bak_S1142_0fd49a34 . rm.py.bak_S1142_fabfa286; the database $(basename "$DBB"). Undo: bash $KDIR/undo_s1142.sh"
