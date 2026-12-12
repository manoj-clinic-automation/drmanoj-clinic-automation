#!/bin/bash
# =============================================================================
#  install_S1236_PROC_SAAMAAN_DESK.sh · kit S1236 (12-Dec-2026, Scan App session 677) · his 'Proc plan final, proceed' 17:59 IST:
#   the procedure's saamaan filled the SAME DAY, by Shavez and by him, from the slips desk.
#   /root/assetapp/procroom.py 4a45254d -> ONE appended block (Kal ke procedures opens on one slip and on today; the day door;
#   /procroom/desk.js; his page's 'Fill now'). THE PARENT'S /root/finance/parchi_desk.py fe370119 -> ONE line (the desk includes
#   the Scan App's script), under the board line planned_S677_desk. No data step.
#  One line:
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1236kit && \cp -rp /root/deploy/repo/deploy_kits/S1236_PROC_SAAMAAN_DESK /tmp/s1236kit && bash /tmp/s1236kit/install_S1236_PROC_SAAMAAN_DESK.sh
#  (DRY=1 before bash: every gate, the walks and the control; NOTHING written.)
# =============================================================================
set -u
KIT="S1236_PROC_SAAMAAN_DESK"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; REPO="${REPO:-/root/deploy/repo}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; FSVC="${FSVC:-clinic-finance}"; F_PORT="${F_PORT:-8106}"
FILES=("assetapp/procroom.py 4a45254d make_s1236.py" "finance/parchi_desk.py fe370119 make_s1236_desk.py")
READS=("assetapp/asset_register.py de3707e7" "assetapp/scanapp_home.py b709ef05")
WALK_N="${WALK_N:-15}"; CTL_N="${CTL_N:-11}"
OTHERS=("S1133 S1133_PROC_SLIP_INPLACE/walk_s1133_app.py" "S1137 S1137_MONTH_SLIPS/walk_s1137_app.py"
        "S1138 S1138_MONTH_BILL_BUTTON/walk_s1138_app.py" "S1229 S1229_LICENCES_ONE_LIST/walk_s1229_app.py")
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1236_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
p8() { m5 "$1" | cut -c1-8; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
kf() { echo "$KDIR/$(basename "$1")"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
slog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$1" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
stg() { echo "$ROOT/$(dirname "$1")/.$(basename "$1").s1236"; }
on_exit() { for e in "${FILES[@]}"; do set -- $e; rm -f "$(stg "$1")"; done; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
apy() { (cd /tmp && TMPDIR="$SCR" TMPW="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 900 "$APY" -u -W ignore -B "$@" 2>&1); }
badlog() { slog "$1" | awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' | grep -iE "NOT mounted|NOT opened|Traceback|S1236" | head -1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  for e in "${FILES[@]}"; do set -- $e; b="$ROOT/$1.bak_S1236_$2"; [ -f "$b" ] && \cp -p "$b" "$ROOT/$1"; say "   $1 $(p8 "$ROOT/$1") (expected $2)"; done
  "$SYSTEMCTL" restart "$ASVC" || true; "$SYSTEMCTL" restart "$FSVC" || true
  say "   restarted: scan app $(wait200 "$A_PORT" /healthz), finance $(wait200 "$F_PORT" /finance/healthz). Nothing in any database was changed. Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
ALL=1
for e in "${FILES[@]}"; do set -- $e; to="$(to_of "$1")"
  [ -n "$to" ] && [ "$(m5 "$(kf "$1")")" = "$to" ] || { say "!! [1/6] the kit's $(basename "$1") is not at its TO pin - nothing installed"; exit 1; }
  [ "$(m5 "$ROOT/$1")" = "$to" ] || ALL=0; done
if [ "$ALL" = 1 ]; then say "$KIT: ALREADY INSTALLED - every file is at the new version."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for e in "${FILES[@]}"; do set -- $e
  [ "$(p8 "$ROOT/$1")" = "$2" ] || stop "!! [2/6] $ROOT/$1 is $(p8 "$ROOT/$1"), expected $2 - changed after this kit was built. STOP, nothing installed. Tell Claude."; done
for r in "${READS[@]}"; do n="${r% *}"; p="${r#* }"; [ "$(p8 "$ROOT/$n")" = "$p" ] || stop "!! [2/6] $ROOT/$n is not at $p - STOP, nothing installed. Tell Claude."; done
mkdir -p "$SCR/from" "$SCR/rebuilt" "$SCR/to" || stop "!! cannot lay out $SCR"
for e in "${FILES[@]}"; do set -- $e; b=$(basename "$1"); \cp -p "$ROOT/$1" "$SCR/from/$b"
  apy "$KDIR/$3" "$SCR/from/$b" "$SCR/rebuilt/$b" >/dev/null || stop "!! [2/6] the rebuild of $b from the box's own file failed - nothing installed"
  [ "$(m5 "$SCR/rebuilt/$b")" = "$(to_of "$1")" ] || stop "!! [2/6] the rebuild of $b on the box differs from the kit's - nothing installed"
  \cp -p "$(kf "$1")" "$SCR/to/$b"; done
PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$KDIR/procroom.py" || stop "!! [2/6] procroom.py does not compile on $APY - nothing installed"
PYTHONPYCACHEPREFIX="$SCR/pyc" "$VPY" -W ignore -m py_compile "$KDIR/parchi_desk.py" || stop "!! [2/6] parchi_desk.py does not compile on $VPY - nothing installed"
say "[2/6] procroom.py and parchi_desk.py at their FROM pins, each rebuilt on the box = the kit's; asset_register / scanapp_home at their pins"
mkdir -p "$SCR/k3old" "$SCR/k3new" && for f in "$ROOT"/assetapp/*.py "$ROOT"/assetapp/*.js "$ROOT"/assetapp/*.json; do if [ -f "$f" ]; then \cp -p "$f" "$SCR/k3old/"; \cp -p "$f" "$SCR/k3new/"; fi; done
\cp -p "$KDIR/procroom.py" "$SCR/k3new/" || stop "!! [3/6] could not lay out the walk - nothing installed"
W1=$(apy "$KDIR/walk_s1236_app.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$SCR/to" | tail -1)
[ "$W1" = "WALK: $WALK_N green, 0 red" ] || stop "!! [3/6] the walk: $W1 - nothing installed"
W2=$(apy "$KDIR/walk_s1236_app.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$SCR/to" | tail -1)
[ "$W2" = "$W1" ] || stop "!! [3/6] the walk a second time: $W2 - nothing installed"
W0=$(apy "$KDIR/walk_s1236_app.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$SCR/from" --expect-red | tail -1)
[ "$W0" = "CONTROL: $CTL_N went red as they must" ] || stop "!! [3/6] the control on the live file: $W0 - nothing installed"
OK_OTHERS=""
for o in "${OTHERS[@]}"; do set -- $o; nm="$1"; wk="$2"
  [ -f "$REPO/deploy_kits/$wk" ] || stop "!! [3/6] $nm's walk is not in the repository - nothing installed"
  a=$(apy "$REPO/deploy_kits/$wk" --live "$SCR/k3old" --shared "$ROOT/shared" --files "$SCR/k3old")
  b=$(apy "$REPO/deploy_kits/$wk" --live "$SCR/k3new" --shared "$ROOT/shared" --files "$SCR/k3new")
  ga="$(echo "$a" | grep -E '^WALK' | tail -1) red $(echo "$a" | awk '/^RED /{print $2}' | paste -sd, -)"
  gb="$(echo "$b" | grep -E '^WALK' | tail -1) red $(echo "$b" | awk '/^RED /{print $2}' | paste -sd, -)"
  [ -n "$(echo "$a" | grep -E '^WALK')" ] && [ "$ga" = "$gb" ] || stop "!! [3/6] $nm's own walk differs: today '$ga', with the new file '$gb' - nothing installed"
  OK_OTHERS="$OK_OTHERS $nm same ($(echo "$ga" | sed 's/WALK: //')) ."; done
say "[3/6] the walk on the real scan app: $W1, twice; the control on the live file: $W0"
say "      the earlier kits' walks, today and with the new file:$OK_OTHERS"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walks and the control green; NOTHING written"; exit 0; fi
a0=$(hz "$A_PORT" /healthz); f0=$(hz "$F_PORT" /finance/healthz)
[ "$a0" = 200 ] && [ "$f0" = 200 ] || stop "!! [4/6] before the install: scan app $a0, finance $f0 - nothing installed"
for e in "${FILES[@]}"; do set -- $e; b="$ROOT/$1.bak_S1236_$2"; { \cp -p "$ROOT/$1" "$b" && [ "$(p8 "$b")" = "$2" ]; } || stop "!! [4/6] could not write the backup of $1 - nothing placed"; done
for e in "${FILES[@]}"; do set -- $e; S="$(stg "$1")"
  { cat "$(kf "$1")" > "$S" && chmod --reference="$ROOT/$1" "$S" 2>/dev/null; chown --reference="$ROOT/$1" "$S" 2>/dev/null; [ "$(m5 "$S")" = "$(to_of "$1")" ]; } || stop "!! [4/6] could not stage $1 - nothing placed"; done
PLACING=1
for e in "${FILES[@]}"; do set -- $e; mv -f "$(stg "$1")" "$ROOT/$1" || restore "the rename of $1"; [ "$(m5 "$ROOT/$1")" = "$(to_of "$1")" ] || restore "the read back of $1"; done
EN=$(cd "$ROOT/assetapp" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$APY" -W ignore -B -c "import procroom as p; print('loads:', p.K_S1236)" 2>&1 | tail -1)
[ "$EN" = "loads: S1236" ] || restore "procroom.py does not load: $EN"
T0=$(date +%s); "$SYSTEMCTL" restart "$ASVC" || restore "the restart of $ASVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
sleep "${NAP:-3}"; bad=$(badlog "$ASVC"); [ -z "$bad" ] || restore "the scan app's log after the restart: $(echo "$bad" | cut -c1-120)"
js=$(hz "$A_PORT" /procroom/desk.js); [ "$js" = 200 ] || restore "the desk's script answers $js"
T0=$(date +%s); "$SYSTEMCTL" restart "$FSVC" || restore "the restart of $FSVC"
c3=$(wait200 "$F_PORT" /finance/healthz); [ "$c3" = 200 ] || restore "finance healthz $c3 after the restart"
sleep "${NAP:-3}"; bad=$(badlog "$FSVC"); [ -z "$bad" ] || restore "the finance log after the restart: $(echo "$bad" | cut -c1-120)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
PLACING=0
say "[4/6] procroom.py placed, scan app restarted, healthz $c2, /procroom/desk.js 200, log clean"
say "[5/6] parchi_desk.py placed (the one include line), finance restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c3, log clean; no data step"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). The slips desk (Shavez and you): 'Saamaan' on each X-ray/Proc slip with a procedure; 'Saamaan baaki N':"
say "      https://followup.dr-manoj.in/finance/slips/desk"
say "      His page's 'Fill now': https://followup.dr-manoj.in/scanapp/procroom"
say "      Backups: procroom.py.bak_S1236_4a45254d, parchi_desk.py.bak_S1236_fe370119. Undo: bash $KDIR/undo_s1236.sh"
