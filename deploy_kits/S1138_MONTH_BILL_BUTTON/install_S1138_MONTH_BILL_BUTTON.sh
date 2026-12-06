#!/bin/bash
# =============================================================================
#  install_S1138_MONTH_BILL_BUTTON.sh · kit S1138 (06-Dec-2026, Scan App session 635) · his 15:40-15:42 IST after S1137.
#   /root/assetapp/procroom.py fe021a8a (S1137): HIS month end -- a clear "Check and save this month's bill" button at the top for each
#   photo not yet saved ("Open the month bill · saved ✓" once saved); on the photo's screen the totals line follows his Save. No data
#   step. No staff or desk screen changes.
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1138kit && \cp -rp /root/deploy/repo/deploy_kits/S1138_MONTH_BILL_BUTTON /tmp/s1138kit && bash /tmp/s1138kit/install_S1138_MONTH_BILL_BUTTON.sh
#  (DRY=1 before bash: every gate, the walks, the control and the live shape; NOTHING written.)
# =============================================================================
set -u
KIT="S1138_MONTH_BILL_BUTTON"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; REPO="${REPO:-/root/deploy/repo}"
ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"
ADB="${ADB:-$ROOT/assetapp/assets.db}"
FILES=("assetapp/procroom.py fe021a8a")
READS=("assetapp/asset_register.py de3707e7" "assetapp/sorting_desk.py ff415d21" "assetapp/clinic_papers.py f65085aa" "assetapp/claude_reader.py fea4045f")
WALK_N="${WALK_N:-18}"; CTRL_N="${CTRL_N:-2}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1138_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
p8() { m5 "$1" | cut -c1-8; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
kf() { echo "$KDIR/$(basename "$1")"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
alog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$ASVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1138"; }
on_exit() { for e in "${FILES[@]}"; do rm -f "$(stg "${e%% *}")"; done; release_lock; rm -rf "${SCR:?}"
  find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
apy() { (cd /tmp && TMPDIR="$SCR" TMPW="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 900 "$APY" -u -W ignore -B "$@" 2>&1); }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; f="$ROOT/$n"; b="$f.bak_S1138_${fr:0:8}"; [ -f "$b" ] && \cp -p "$b" "$f"; done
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
  && apy "$KDIR/make_s1138.py" "$SCR/from" "$SCR/rebuilt" >/dev/null || stop "!! [2/6] the rebuild from the box's own files failed - nothing installed"
for e in "${FILES[@]}"; do n="${e%% *}"; [ "$(m5 "$SCR/rebuilt/$(basename "$n")")" = "$(to_of "$n")" ] || stop "!! [2/6] the rebuild of $(basename "$n") on the box differs from the kit's - nothing installed"
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$(kf "$n")" || stop "!! [2/6] $(basename "$n") does not compile on $APY - nothing installed"; done
say "[2/6] procroom.py at its FROM pin, rebuilt on the box = the kit's; asset_register / sorting_desk / clinic_papers / claude_reader at their pins"
mkdir -p "$SCR/to" "$SCR/n913" && \cp -p "$(kf assetapp/procroom.py)" "$SCR/to/" && \cp -p "$(kf assetapp/procroom.py)" "$SCR/n913/" \
  || stop "!! [3/6] could not lay out the walk - nothing installed"
W1=$(apy "$KDIR/walk_s1138_app.py" --live "$ROOT/assetapp" --files "$SCR/to" | tail -1)
[ "$W1" = "WALK: $WALK_N green, 0 red" ] || stop "!! [3/6] the walk: $W1 - nothing installed"
W2=$(apy "$KDIR/walk_s1138_app.py" --live "$ROOT/assetapp" --files "$SCR/to" | tail -1)
[ "$W2" = "$W1" ] || stop "!! [3/6] the walk a second time: $W2 - nothing installed"
W0=$(apy "$KDIR/walk_s1138_app.py" --live "$ROOT/assetapp" --files "$SCR/from" --expect-red | tail -1)
[ "$W0" = "CONTROL: $CTRL_N red; went red as they must" ] || stop "!! [3/6] the control on the live file: $W0 - nothing installed"
K1=$(apy "$REPO/deploy_kits/S831_PROCROOM_SIMPLE/walk_s831_app.py" --live "$ROOT/assetapp" --files "$SCR/to")
K1R=$(echo "$K1" | grep '^RED' | cut -c1-9 | tr -d ' ' | tr '\n' ' '); K1=$(echo "$K1" | tail -1)
# S831's own S6 reads "not saved on the desk yet" and a rate as plain text -- S1133 opens the slip in place and puts the rate in a box (his
# mock-up): that red is right. G1 pins the staff screen to S656's bytes -- red on the live file too since S913 (the next-day screen).
[ "$K1" = "WALK S831 APP: 22 green, 2 red" ] && [ "$K1R" = "REDS6 REDG1 " ] || stop "!! [3/6] S831's own walk on the new file: $K1 ($K1R) - nothing installed"
K2=$(apy "$REPO/deploy_kits/S913_PROCROOM_NEXT_DAY/walk_s913.py" "$SCR/n913" | tail -1)
[ "$K2" = "WALK 10/10" ] || stop "!! [3/6] S913's own walk on the new file: $K2 - nothing installed"
K3=$(apy "$REPO/deploy_kits/S1133_PROC_SLIP_INPLACE/walk_s1133_app.py" --live "$ROOT/assetapp" --files "$SCR/to" | tail -1)
[ "$K3" = "WALK: 13 green, 0 red" ] || stop "!! [3/6] S1133's own walk on the new file: $K3 - nothing installed"
K4=$(apy "$REPO/deploy_kits/S1137_MONTH_SLIPS/walk_s1137_app.py" --live "$ROOT/assetapp" --files "$SCR/to" | tail -1)
[ "$K4" = "WALK: 16 green, 0 red" ] || stop "!! [3/6] S1137's own walk on the new file: $K4 - nothing installed"
L1=$(apy "$KDIR/live_s1138.py" --live "$ROOT/assetapp" --files "$SCR/to" --db "$ADB")
LL=$(echo "$L1" | tail -1)
case "$LL" in "LIVE: "*) ;; *) echo "$L1" | tail -12; stop "!! [3/6] the live shape: $LL - nothing installed";; esac
say "[3/6] the walk on the real scan app: $W1, twice; the control on the live file: $W0"
say "      S831's walk $K1 (S6 and G1 red as at S1133); S913's walk $K2; S1133's walk $K3; S1137's walk $K4"
say "      the live shape (a copy of the live database; nothing read) -- each month end and its buttons:"
echo "$L1" | sed -n '1,40p' | sed 's/^/      /'
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walks, the control and the live shape green; NOTHING written"; exit 0; fi
a0=$(hz "$A_PORT" /healthz); [ "$a0" = 200 ] || stop "!! [4/6] before the install scan app healthz $a0 - nothing installed"
for e in "${FILES[@]}"; do n="${e%% *}"; fr="${e#* }"; b="$ROOT/$n.bak_S1138_${fr:0:8}"
  { \cp -p "$ROOT/$n" "$b" && [ "$(p8 "$b")" = "${fr:0:8}" ]; } || stop "!! [4/6] could not write the backup of $n - nothing placed"; done
DBB="$ADB.bak_S1138_$STAMP"
apy -c "
import sqlite3, sys
s = sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True, timeout=30); d = sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()
print('ok')" "$ADB" "$DBB" | grep -qx ok || stop "!! [4/6] could not back up the database - nothing placed"
for e in "${FILES[@]}"; do n="${e%% *}"; S="$(stg "$n")"; f="$ROOT/$n"
  { cat "$(kf "$n")" > "$S" && chmod --reference="$f" "$S" 2>/dev/null; chown --reference="$f" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$n")" ]; } || stop "!! [4/6] could not stage $n - nothing placed"; done
PLACING=1
for e in "${FILES[@]}"; do n="${e%% *}"; mv -f "$(stg "$n")" "$ROOT/$n" || restore "the rename of $n"
  [ "$(m5 "$ROOT/$n")" = "$(to_of "$n")" ] || restore "the read back of $n"; done
T0=$(date +%s); "$SYSTEMCTL" restart "$ASVC" || restore "the restart of $ASVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
sleep "${NAP:-3}"; bad=$(alog | awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' | grep -iE "NOT mounted|Traceback|procroom|S1138" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] procroom.py placed and read back; $ASVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c2, the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
PLACING=0
say "[5/6] no data step (the page reads what is there)"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). His month end: https://followup.dr-manoj.in/scanapp/procroom/month"
say "      Backup: procroom.py.bak_S1138_fe021a8a; the database $(basename "$DBB"). Undo: bash $KDIR/undo_s1138.sh"
