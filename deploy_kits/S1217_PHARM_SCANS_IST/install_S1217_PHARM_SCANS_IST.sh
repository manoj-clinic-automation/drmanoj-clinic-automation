#!/bin/bash
# =============================================================================
#  install_S1217_PHARM_SCANS_IST.sh · kit S1217 (11-Dec-2026, Scan App session 673) · F-2107: the Sanjeevni scans page and the All-scans
#   tile read created_at (SQLite UTC) as IST. /root/assetapp/scanapp_home.py 9b10768b (S1216) -> +330 minutes, S737's rule: the time shown,
#   the day a scan is listed under, the month it falls in, and 'today'. Nothing else changes.
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1217kit && \cp -rp /root/deploy/repo/deploy_kits/S1217_PHARM_SCANS_IST /tmp/s1217kit && bash /tmp/s1217kit/install_S1217_PHARM_SCANS_IST.sh
#  (DRY=1 before bash: every gate, the walks, the control and the live shape; NOTHING written.)
# =============================================================================
set -u
KIT="S1217_PHARM_SCANS_IST"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; REPO="${REPO:-/root/deploy/repo}"
ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
ADB="${ADB:-$ROOT/assetapp/assets.db}"; FDB="${FDB:-$ROOT/finance/finance.db}"
FILES=("assetapp/scanapp_home.py 9b10768b")
READS=("assetapp/asset_register.py de3707e7" "assetapp/sorting_desk.py fda55ebe" "assetapp/clinic_papers.py f65085aa")
WALK_N="${WALK_N:-17}"
# the earlier kits' walks on the new files: name · walk · how it takes the files (to = --files the kit's file; app = --app the whole app) · its exact last line · the ids red by design
OTHERS=()
# by design: S674's V16 / V17 / V22 are red on the live file too (S746 changed the statement's bills, D845); S1214's P17 read 'no demand-order button before K2'
K1WALK="S1216_SCANAPP_HOME/walk_s1216_app.py"; K1WANT="WALK: 16 green, 0 red"; K1RED=""
# the bar's and the home's own kits: S838's B1 read the old group titles (the mock-up renames them); its verdict is the line starting WALK
HOMEW=("S737 S737_RECENT_SCANS/walk_s737_app.py APP_WALK:_14_of_14_green -"
       "S838 S838_SCANAPP_GOTO/walk_s838_app.py WALK_S838_APP:_8_green,_1_red B1")
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1217_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
p8() { m5 "$1" | cut -c1-8; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
kf() { echo "$KDIR/$(basename "$1")"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
alog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$ASVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1217"; }
on_exit() { for e in "${FILES[@]}"; do rm -f "$(stg "${e%% *}")"; done;  release_lock; rm -rf "${SCR:?}"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
apy() { (cd /tmp && TMPDIR="$SCR" TMPW="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 900 "$APY" -u -W ignore -B "$@" 2>&1); }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; f="$ROOT/$n"; b="$f.bak_S1217_${fr:0:8}"; [ -f "$b" ] && \cp -p "$b" "$f"; done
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
  && apy "$KDIR/make_s1217.py" "$SCR/from" "$SCR/rebuilt" >/dev/null || stop "!! [2/6] the rebuild from the box's own files failed - nothing installed"
for e in "${FILES[@]}"; do n="${e%% *}"; [ "$(m5 "$SCR/rebuilt/$(basename "$n")")" = "$(to_of "$n")" ] || stop "!! [2/6] the rebuild of $(basename "$n") on the box differs from the kit's - nothing installed"
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$(kf "$n")" || stop "!! [2/6] $(basename "$n") does not compile on $APY - nothing installed"; done
say "[2/6] scanapp_home.py at its FROM pin, rebuilt on the box = the kit's; asset_register / sorting_desk / clinic_papers at their pins"
lay() { mkdir -p "$SCR/to" "$SCR/k3app" || return 1
  for e in "${FILES[@]}"; do \cp -p "$(kf "${e%% *}")" "$SCR/to/" || return 1; done
  for f in "$ROOT"/assetapp/*.py "$ROOT"/assetapp/*.js "$ROOT"/assetapp/*.json; do if [ -f "$f" ]; then \cp -p "$f" "$SCR/k3app/" || return 1; fi; done
  \cp -p "$SCR"/to/*.py "$SCR/k3app/"; }
lay || stop "!! [3/6] could not lay out the walk - nothing installed"
W1=$(apy "$KDIR/walk_s1217_app.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$SCR/to" | tail -1)
[ "$W1" = "WALK: $WALK_N green, 0 red" ] || stop "!! [3/6] the walk: $W1 - nothing installed"
W2=$(apy "$KDIR/walk_s1217_app.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$SCR/to" | tail -1)
[ "$W2" = "$W1" ] || stop "!! [3/6] the walk a second time: $W2 - nothing installed"
W0=$(apy "$KDIR/walk_s1217_app.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$SCR/from" --expect-red | tail -1)
case "$W0" in "CONTROL: "*" went red as they must") ;; *) stop "!! [3/6] the control on the live file: $W0 - nothing installed";; esac
OK_OTHERS=""
for o in "${OTHERS[@]}"; do set -- $o; nm="$1"; wk="$2"; how="$3"; want="${4//_/ }"; reds="$5"
  if [ "$how" = app ]; then out=$(apy "$REPO/deploy_kits/$wk" --app "$SCR/k3app"); else out=$(apy "$REPO/deploy_kits/$wk" --live "$SCR/k3app" --files "$SCR/to"); fi
  got=$(echo "$out" | tail -1); rid=$(echo "$out" | awk '/^RED /{print $2}' | paste -sd, -); [ -n "$rid" ] || rid="-"
  [ "$got" = "$want" ] && [ "$rid" = "$reds" ] || stop "!! [3/6] $nm's own walk on the new file: $got (red: $rid; expected $want, red $reds) - nothing installed"
  OK_OTHERS="$OK_OTHERS $nm ok$([ "$reds" = - ] || echo " ($reds by design)") ."; done
K1O=$(apy "$REPO/deploy_kits/$K1WALK" --live "$SCR/k3app" --shared "$ROOT/shared" --files "$SCR/k3app"); K1G=$(echo "$K1O" | tail -1); K1R=$(echo "$K1O" | awk '/^RED /{print $2}' | paste -sd, -)
[ "$K1G" = "$K1WANT" ] && [ "$K1R" = "$K1RED" ] || stop "!! [3/6] S1216's own walk on the new file: $K1G (red: $K1R; expected $K1WANT, red $K1RED) - nothing installed"
OK_OTHERS="$OK_OTHERS S1216 ok ."
for o in "${HOMEW[@]}"; do set -- $o; nm="$1"; wk="$2"; want="${3//_/ }"; reds="$4"
  bx=""; [ "$nm" = S838 ] && bx="--box"                                 # S838's own install ran it with --box (no node on the box: B6 reads the script there)
  out=$(apy "$REPO/deploy_kits/$wk" --live "$SCR/k3app" --shared "$ROOT/shared" --files "$SCR/k3app" $bx); got=$(echo "$out" | grep -E '^(WALK|APP WALK)' | tail -1)
  rid=$(echo "$out" | awk '/^RED /{print $2}' | paste -sd, -); [ -n "$rid" ] || rid="-"
  [ "$got" = "$want" ] && [ "$rid" = "$reds" ] || stop "!! [3/6] $nm's own walk on the new files: $got (red: $rid; expected $want, red $reds) - nothing installed"
  OK_OTHERS="$OK_OTHERS $nm ok$([ "$reds" = - ] || echo " ($reds by design)") ."; done
L1=$(apy "$KDIR/live_s1217.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$SCR/to" --db "$ADB" --fin "$FDB")
LL=$(echo "$L1" | tail -1)
case "$LL" in "LIVE: "*) ;; *) echo "$L1" | sed 's/^/      /' | tail -12; stop "!! [3/6] the live shape: $LL - nothing installed";; esac
say "[3/6] the walk on the real scan app: $W1, twice; the control on the live file: $W0"
say "      the earlier kits' walks on the new files:$OK_OTHERS"
echo "$L1" | grep -E '^  (home|goto|pharm)' | cut -c1-230 | sed 's/^/      /'
say "      the live shape (a copy of the live database): ${LL#LIVE: }"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walks, the control and the live shape green; NOTHING written"; exit 0; fi
a0=$(hz "$A_PORT" /healthz); [ "$a0" = 200 ] || stop "!! [4/6] before the install scan app healthz $a0 - nothing installed"
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; b="$ROOT/$n.bak_S1217_${fr:0:8}"
  { \cp -p "$ROOT/$n" "$b" && [ "$(p8 "$b")" = "${fr:0:8}" ]; } || stop "!! [4/6] could not write the backup of $n - nothing placed"; done
DBB="$ADB.bak_S1217_$STAMP"
apy -c "
import sqlite3, sys
s = sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True, timeout=30); d = sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()
print('ok')" "$ADB" "$DBB" | grep -qx ok || stop "!! [4/6] could not back up the database - nothing placed"
for e in "${FILES[@]}"; do n="${e%% *}"; S="$(stg "$n")"; f="$ROOT/$n"
  { cat "$(kf "$n")" > "$S" && chmod --reference="$f" "$S" 2>/dev/null; chown --reference="$f" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
for e in "${FILES[@]}"; do n="${e%% *}"; mv -f "$(stg "$n")" "$ROOT/$n" || restore "the rename of $n"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
EN=$(cd "$ROOT/assetapp" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$APY" -W ignore -B -c "import sys, stationery as s, scanapp_home as h; print('loads:', h.VERSION, h.FIX)" 2>&1 | tail -1)
case "$EN" in "loads: S1216 S1217") ;; *) restore "the two files do not load: $EN";; esac
T0=$(date +%s); "$SYSTEMCTL" restart "$ASVC" || restore "the restart of $ASVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
sleep "${NAP:-3}"; bad=$(alog | awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' | grep -iE "NOT mounted|NOT opened|Traceback|S1214|S1215|S1216|S1217" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
PLACING=0
say "[4/6] scanapp_home.py placed and read back; $ASVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c2, the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && { PLACING=1; restore "rehearsal: a forced red at [5/6]"; }
say "[5/6] no data step"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). The Sanjeevni scans page in IST:"
say "      https://followup.dr-manoj.in/scanapp/  .  https://followup.dr-manoj.in/scanapp/pharmacy-scans"
say "      Backup: scanapp_home.py.bak_S1217_9b10768b; the database $(basename "$DBB"). Undo: bash $KDIR/undo_s1217.sh"
