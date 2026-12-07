#!/bin/bash
# =============================================================================
#  install_S1150_RECEPTION_FUEL_DOORS.sh · kit S1150 (07-Dec-2026, Scan App session 642) · the owner's word 18:10 / 18:57 06-Dec
#   (the parent's S638 plan s1, messages/parent_S638_2) and 05:22 07-Dec ("build it"). /root/assetapp/rm.py 35373600 (S1142): the genset
#   diesel screen (/rm/fuel) and the scooty / bike petrol + bike meter screen (/rm/vehicles/log) open to the RECEPTION login too, each
#   while its switch is ON; the shared login is recorded as the person its picker names ('Shivani (Reception)'). Data step: both switches
#   ON (rm.diesel_on . rm.vehicles_staff_on), their earlier values kept beside the database for the undo. No new table.
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1150kit && \cp -rp /root/deploy/repo/deploy_kits/S1150_RECEPTION_FUEL_DOORS /tmp/s1150kit && bash /tmp/s1150kit/install_S1150_RECEPTION_FUEL_DOORS.sh
#  (DRY=1 before bash: every gate, the walks, the control and the live shape; NOTHING written.)
# =============================================================================
set -u
KIT="S1150_RECEPTION_FUEL_DOORS"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; REPO="${REPO:-/root/deploy/repo}"
ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
ADB="${ADB:-$ROOT/assetapp/assets.db}"
FILES=("assetapp/rm.py 35373600")
READS=("assetapp/asset_register.py de3707e7" "assetapp/asset_machine.py 542e2649" "assetapp/sorting_desk.py fda55ebe" "assetapp/clinic_papers.py f65085aa"
       "assetapp/renewals_one.py 500176b9" "assetapp/batteries.py bb082b4c")
WALK_N="${WALK_N:-18}"
# the other kits' walks on the new files: name · walk · files folder · the exact last line · the ids that must be red (by design)
OTHERS=("S1120 S1120_VEHICLES_CORE/walk_s1120_app.py to WALK:_20_green,_0_red -"
        "S1059 S1059_RM_CORE/walk_s1059_app.py k1 WALK:_55_green,_0_red -"
        "S1068 S1068_RM_UPKEEP/walk_s1068_app.py to WALK:_20_green,_0_red -"
        "S1126 S1126_TRACKER_DOOR/walk_s1126_app.py to WALK:_12_green,_0_red -"
        "S1131 S1131_VEHICLE_PAPERS/walk_s1131_app.py full WALK:_5_green,_0_red -"
        "S1142 S1142_ADD_THE_PAPER/walk_s1142_app.py full WALK:_19_green,_0_red -"
        "S1077 S1077_FUEL_PAGE/walk_s1077_app.py to WALK:_17_green,_1_red P1"
        "S1124 S1124_VEHICLE_STAFF_SCREEN/walk_s1124_app.py to WALK:_15_green,_2_red O2,X1")
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1150_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
SWF="$ADB.s1150_switches_before"
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
p8() { m5 "$1" | cut -c1-8; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
kf() { echo "$KDIR/$(basename "$1")"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
alog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$ASVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1150"; }
on_exit() { for e in "${FILES[@]}"; do rm -f "$(stg "${e%% *}")"; done; release_lock; rm -rf "${SCR:?}"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
apy() { (cd /tmp && TMPDIR="$SCR" TMPW="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 900 "$APY" -u -W ignore -B "$@" 2>&1); }
swset() { apy -c "
import sqlite3, sys, json, datetime
d = sqlite3.connect(sys.argv[1], timeout=30)
for kv in sys.argv[2:]:
    k, v = kv.split('=', 1)
    d.execute('INSERT OR REPLACE INTO settings(key, value) VALUES(?,?)', (k, v))
    d.execute('INSERT INTO rm_audit(at, who, job_id, action, detail) VALUES(?,?,NULL,?,?)',
              (datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S'), 'S1150 install', 'switch', json.dumps({k: v})))
d.commit()
print(' '.join('%s=%s' % (k, (d.execute('SELECT value FROM settings WHERE key=?', (k,)).fetchone() or [''])[0]) for k in [a.split('=')[0] for a in sys.argv[2:]]))
" "$ADB" "$@"; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; f="$ROOT/$n"; b="$f.bak_S1150_${fr:0:8}"; [ -f "$b" ] && \cp -p "$b" "$f"; done
  if [ -f "$SWF" ]; then swset $(cat "$SWF") >/dev/null || true; fi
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
  && apy "$KDIR/make_s1150.py" "$SCR/from" "$SCR/rebuilt" >/dev/null || stop "!! [2/6] the rebuild from the box's own files failed - nothing installed"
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
W1=$(apy "$KDIR/walk_s1150_app.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$SCR/to" | tail -1)
[ "$W1" = "WALK: $WALK_N green, 0 red" ] || stop "!! [3/6] the walk: $W1 - nothing installed"
W2=$(apy "$KDIR/walk_s1150_app.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$SCR/to" | tail -1)
[ "$W2" = "$W1" ] || stop "!! [3/6] the walk a second time: $W2 - nothing installed"
W0=$(apy "$KDIR/walk_s1150_app.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$SCR/from" --expect-red | tail -1)
case "$W0" in "CONTROL: "*" went red as they must") ;; *) stop "!! [3/6] the control on the live file: $W0 - nothing installed";; esac
OK_OTHERS=""
for o in "${OTHERS[@]}"; do set -- $o; nm="$1"; wk="$2"; fd="$3"; want="${4//_/ }"; reds="$5"
  out=$(apy "$REPO/deploy_kits/$wk" --live "$SCR/k3app" --shared "$ROOT/shared" --files "$SCR/$fd")
  got=$(echo "$out" | tail -1); rid=$(echo "$out" | awk '/^RED /{print $2}' | paste -sd, -); [ -n "$rid" ] || rid="-"
  [ "$got" = "$want" ] && [ "$rid" = "$reds" ] || stop "!! [3/6] $nm's own walk on the new files: $got (red: $rid; expected $want, red $reds) - nothing installed"
  OK_OTHERS="$OK_OTHERS $nm ${want#WALK: }$([ "$reds" = - ] || echo " ($reds by design)") ."; done
L1=$(apy "$KDIR/live_s1150.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$SCR/to" --db "$ADB" | tail -1)
case "$L1" in "LIVE: "*) ;; *) stop "!! [3/6] the live shape: $L1 - nothing installed";; esac
say "[3/6] the walk on the real scan app: $W1, twice; the control on the live file: $W0"
say "      the other kits' walks on the new files:$OK_OTHERS"
say "      the live shape (a copy of the live database): ${L1#LIVE: }"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walks, the control and the live shape green; NOTHING written"; exit 0; fi
a0=$(hz "$A_PORT" /healthz); [ "$a0" = 200 ] || stop "!! [4/6] before the install scan app healthz $a0 - nothing installed"
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; b="$ROOT/$n.bak_S1150_${fr:0:8}"
  { \cp -p "$ROOT/$n" "$b" && [ "$(p8 "$b")" = "${fr:0:8}" ]; } || stop "!! [4/6] could not write the backup of $n - nothing placed"; done
DBB="$ADB.bak_S1150_$STAMP"
apy -c "
import sqlite3, sys
s = sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True, timeout=30); d = sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()
print('ok')" "$ADB" "$DBB" | grep -qx ok || stop "!! [4/6] could not back up the database - nothing placed"
BEFORE=$(apy -c "
import sqlite3, sys
d = sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True, timeout=30)
print(' '.join('%s=%s' % (k, ((d.execute('SELECT value FROM settings WHERE key=?', (k,)).fetchone() or [''])[0] or 'off')) for k in ('rm.diesel_on', 'rm.vehicles_staff_on')))
" "$ADB" | tail -1)
case "$BEFORE" in "rm.diesel_on="*" rm.vehicles_staff_on="*) echo "$BEFORE" > "$SWF" ;; *) stop "!! [4/6] could not read the two switches ($BEFORE) - nothing placed";; esac
for e in "${FILES[@]}"; do n="${e%% *}"; S="$(stg "$n")"; f="$ROOT/$n"
  { cat "$(kf "$n")" > "$S" && chmod --reference="$f" "$S" 2>/dev/null; chown --reference="$f" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
for e in "${FILES[@]}"; do n="${e%% *}"; mv -f "$(stg "$n")" "$ROOT/$n" || restore "the rename of $n"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
EN=$(cd "$ROOT/assetapp" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$APY" -W ignore -B "$ROOT/assetapp/rm.py" --ensure "$ADB" 2>&1 | tail -1)
case "$EN" in "rm S1059: tables ready"*rm_vfuel*) ;; *) restore "the R&M tables: $EN";; esac
T0=$(date +%s); "$SYSTEMCTL" restart "$ASVC" || restore "the restart of $ASVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
# only the NEW server's lines (after its last "Starting gunicorn"): the old master's own shutdown logging can print a traceback (F, S1068)
sleep "${NAP:-3}"; bad=$(alog | awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' | grep -iE "NOT mounted|NOT opened|Traceback|S1150" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
PLACING=0
say "[4/6] rm.py placed and read back; $ASVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c2, the log clean"
PLACING=1
ON=$(swset rm.diesel_on=on rm.vehicles_staff_on=on | tail -1)
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
[ "$ON" = "rm.diesel_on=on rm.vehicles_staff_on=on" ] || restore "the two switches: $ON"
PLACING=0
say "[5/6] both switches ON (before: $BEFORE; kept in $(basename "$SWF") for the undo) -- reception, Shavez and you may open both screens"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). The screens: https://followup.dr-manoj.in/scanapp/rm/fuel . https://followup.dr-manoj.in/scanapp/rm/vehicles/log"
say "      Backup: rm.py.bak_S1150_35373600; the database $(basename "$DBB"). Undo: bash $KDIR/undo_s1150.sh"
