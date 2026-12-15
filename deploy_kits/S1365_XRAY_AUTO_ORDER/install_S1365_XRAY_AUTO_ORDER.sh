#!/bin/bash
# =============================================================================
#  install_S1365_XRAY_AUTO_ORDER.sh · kit S1365 (15-Dec-2026, Scan App session 711; a PLANNED line for the parent's X-ray module)
#  His 'Build' 12:07 IST on the X-ray mock-up v5: X-ray film orders made and sent by themselves.
#   finance/xray_order.py   NEW  the automatic order, its pages, his page's cards, the console door (behind xray.auto_order on his
#                                Switches card -- the Scan App's kit S1364 registers it; absent = OFF).
#   finance/xray_film.py    bec8b871 -> TO: ONE appended block (the guarded mount of xray_order), rebuilt here from the box's own bytes.
#   finance.db              data step: Sanjeevni's door takes kind xray_film / caller xray_order; the tables xo_order/xo_alloc/xo_note.
#   crontab                 + one line tagged # S1365_XRAY_AUTO_ORDER (every 30 minutes, 08:00-20:30 IST).
#  Install S1364 first (same publish). One line (keeps running if the window closes; output also in /root/deploy/S1365_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1365kit && \cp -rp /root/deploy/repo/deploy_kits/S1365_XRAY_AUTO_ORDER /tmp/s1365kit && : > /root/deploy/S1365_install.log && (setsid nohup bash /tmp/s1365kit/install_S1365_XRAY_AUTO_ORDER.sh > /root/deploy/S1365_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1365_install.log)
#  (DRY=1 before bash: every gate and the walks; NOTHING written.)  Switch: touch /root/finance/_off/S1365_OFF stops the runs.
# =============================================================================
set -u
KIT="S1365_XRAY_AUTO_ORDER"; TAG="# S1365_XRAY_AUTO_ORDER"
FROM="bec8b871f2286629286071570b29db94"; TO="79d202b15498ddd6c8355799d46c710f"; XO_TO="c45b88b25ec8623f5bde0d7da0293636"; XP_PIN="c18a0a5e1ec91cb0eb439822b07ac2b6"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; FSVC="${FSVC:-clinic-finance}"
CRON="${CRONTAB_CMD:-crontab}"; FDB="${FDB:-$ROOT/finance/finance.db}"
LF="$ROOT/finance/xray_film.py"; XO="$ROOT/finance/xray_order.py"
CONTROL_RED_MIN="${CONTROL_RED_MIN:-15}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1365_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; DATA=0
BAK="$LF.bak_S1365_${FROM:0:8}"; CRONB="$ROOT/deploy/crontab_before_S1365_$STAMP.txt"
LINE="*/30 8-20 * * * [ -e $ROOT/finance/_off/ALL_OFF ] || (cd $ROOT/finance && mkdir -p logs && TZ=Asia/Kolkata $VPY -B $ROOT/finance/xray_order.py --tick >> $ROOT/finance/logs/xray_order.log 2>&1) $TAG"
say() { echo "$@"; }
m5() { md5sum "$1" 2>/dev/null | cut -d' ' -f1; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
alog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$FSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
cronn() { $CRON -l 2>/dev/null | grep -cF "$TAG"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$ROOT/finance/.xray_film.py.s1365" "$ROOT/finance/.xray_order.py.s1365"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
apy() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 900 "$APY" -u -W ignore -B "$@" 2>&1); }
step() { apy "$KDIR/step_s1365.py" "$FDB" "$@"; }
walk() { apy "$KDIR/walk_s1365.py" --finance "$ROOT/finance" ${1:+--files "$1"} --mode "$2"; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  [ "$DATA" = 1 ] && step undo | head -1 | sed 's/^/   data step: /'
  [ -f "$BAK" ] && \cp -p "$BAK" "$LF"; [ -f "$XO" ] && mv -f "$XO" "$XO.removed_S1365_$STAMP"
  [ -s "$CRONB" ] && $CRON "$CRONB"
  "$SYSTEMCTL" restart "$FSVC" || true
  say "   xray_film.py $(m5 "$LF" | cut -c1-8) (expected ${FROM:0:8}); xray_order.py $( [ -e "$XO" ] && echo 'STILL THERE' || echo 'set aside'); cron $(cronn); finance $(wait200 8106 /finance/healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/5] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ "$(m5 "$KDIR/xray_film.py")" = "$TO" ] && [ "$(m5 "$KDIR/xray_order.py")" = "$XO_TO" ] || { say "!! [1/5] the kit's files are not at their TO pins - nothing installed"; exit 1; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
LIVE=$(m5 "$LF"); NOW=$(step check | tail -1)
echo "$NOW" | grep -qE "^STATE " || stop "!! [1/5] finance.db's settings could not be read: $(echo "$NOW" | cut -c1-140) - nothing installed"
if [ "$LIVE" = "$TO" ] && [ "$(m5 "$XO")" = "$XO_TO" ] && [ "$(cronn)" = 1 ] && echo "$NOW" | grep -q "kinds=y callers=y"; then say "$KIT: ALREADY INSTALLED ($NOW; cron 1)"; exit 0; fi
[ "$LIVE" = "$FROM" ] || stop "!! [1/5] $LF is ${LIVE:0:8}, expected ${FROM:0:8} - changed after this kit was built. STOP, nothing installed. Tell Claude."
[ "$(m5 "$ROOT/finance/xray_place.py")" = "$XP_PIN" ] || stop "!! [1/5] xray_place.py is $(m5 "$ROOT/finance/xray_place.py" | cut -c1-8), expected ${XP_PIN:0:8} - STOP, nothing installed. Tell Claude."
[ -e "$XO" ] && stop "!! [1/5] xray_order.py is already there but not at its pin - STOP, nothing installed. Tell Claude."
[ "$(cronn)" = 0 ] || stop "!! [1/5] the crontab already holds a $TAG line - STOP, nothing installed. Tell Claude."
if [ "${DRY:-0}" = 1 ]; then say "[1/5] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/5] kit gates green; the build lock taken by $KIT"
else say "!! [1/5] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
mkdir -p "$SCR/to"
apy "$KDIR/make_s1365.py" "$LF" "$KDIR/block_s1365_xray_film.py" "$SCR/to/xray_film.py" | grep -q "^MADE $TO" && cmp -s "$SCR/to/xray_film.py" "$KDIR/xray_film.py" \
  || stop "!! [2/5] the rebuild from the box's own xray_film.py does not match the kit's - nothing installed"
\cp -p "$KDIR/xray_order.py" "$SCR/to/"
for f in "$SCR/to/xray_film.py" "$SCR/to/xray_order.py" "$KDIR/walk_s1365.py" "$KDIR/step_s1365.py"; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$f" || stop "!! [2/5] $(basename "$f") does not compile - nothing installed"; done
say "[2/5] xray_film.py ${LIVE:0:8}: the kit's file rebuilt from the box's own bytes and equal; xray_place ${XP_PIN:0:8}; everything compiles; $NOW"
WK=$(walk "$SCR/to" kit); FK=$(echo "$WK" | awk '/^FAILS /{print $2}' | tail -1)
[ "${FK:-x}" = 0 ] || { echo "$WK" | grep -E "^RED|Traceback|Error" | head -8 | cut -c1-220; stop "!! [3/5] the walk with the new files: ${FK:-?} red - nothing installed. Send a photo of this screen to Claude."; }
FO=$(walk "" control | awk '/^FAILS /{print $2}' | tail -1)
[ "${FO:-0}" -ge "$CONTROL_RED_MIN" ] || stop "!! [3/5] the control (the box's files) fails ${FO:-?} (at least $CONTROL_RED_MIN expected) - nothing installed"
say "[3/5] the walk on the box's X-ray modules: $(echo "$WK" | awk '/^FAILS /{print $4}' | tail -1) green with the new files; the control $FO red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walks green; NOTHING written"; exit 0; fi
f0=$(hz 8106 /finance/healthz); [ "$f0" = 200 ] || stop "!! [4/5] before the install finance healthz $f0 - nothing installed"
{ \cp -p "$LF" "$BAK" && [ "$(m5 "$BAK")" = "$FROM" ]; } || stop "!! [4/5] could not write the backup of xray_film.py - nothing placed"
$CRON -l > "$CRONB" 2>/dev/null; [ -s "$CRONB" ] || stop "!! [4/5] could not save the crontab - nothing placed"
PLACING=1
for f in xray_order.py xray_film.py; do
  S="$ROOT/finance/.$f.s1365"; cat "$KDIR/$f" > "$S" && chmod --reference="$LF" "$S" 2>/dev/null; chown --reference="$LF" "$S" 2>/dev/null
  [ "$(m5 "$S")" = "$(m5 "$KDIR/$f")" ] && mv -f "$S" "$ROOT/finance/$f" || restore "placing $f"; done
[ "$(m5 "$LF")" = "$TO" ] && [ "$(m5 "$XO")" = "$XO_TO" ] || restore "the read back of the files"
P=$(step apply); DATA=1
echo "$P" | grep -qE "^(APPLIED|ALREADY)" || { DATA=0; restore "the data step: $(echo "$P" | head -1 | cut -c1-140)"; }
E=$( (cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$VPY" -B "$XO" --ensure "$FDB" 2>&1) | tail -1)
echo "$E" | grep -q "tables ready" || restore "the tables: $(echo "$E" | cut -c1-140)"
{ grep -vF "$TAG" "$CRONB"; echo "$LINE"; } > "$SCR/cron.new" && $CRON "$SCR/cron.new" && [ "$(cronn)" = 1 ] || restore "the cron line"
T0=$(date +%s); "$SYSTEMCTL" restart "$FSVC" || restore "the restart of $FSVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/5]"
c2=$(wait200 8106 /finance/healthz); [ "$c2" = 200 ] || restore "finance healthz $c2 after the restart"
sleep "${NAP:-3}"; bad=$(alog | grep -iE "xray_order NOT mounted|xray_film NOT mounted|xray_place NOT mounted|S1365" | head -2)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
SC=$( (cd "$ROOT/finance" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$VPY" -B "$XO" --selfcheck "$FDB" 2>&1) | tail -1)
echo "$SC" | grep -q "^xray_order S1365" || restore "the self-check: $(echo "$SC" | cut -c1-140)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/5]"
PLACING=0
say "[4/5] xray_order.py placed ${XO_TO:0:8}; xray_film.py ${TO:0:8} (backup $BAK); data step: $(echo "$P" | head -1); cron line in (crontab saved $CRONB); $FSVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c2, the log clean"
say "[5/5] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'); $SC -- OFF until 'Automatic X-ray film orders' is switched on (his Switches card). Undo: bash $KDIR/undo_s1365.sh"
