#!/bin/bash
# =============================================================================
#  install_S1262_NAMIT_INSURANCE_WA.sh · kit S1262 (13-Dec-2026, Scan App session 684) · his FINAL 19:43 12-Dec, his word 13:14 13-Dec
#   /root/assetapp/renewals_one.py 500176b9 -> a5bc512f (ONE appended block, rebuilt here from the box's own bytes) + one cron line:
#   the scooty's and the bike's insurance -> a WhatsApp to Namit on Variety Stationers' number from the reception phone, 1 month and
#   7 days before, through the pharmacy chat's door /root/finance/reception_phone_queue.py (S1261). Switch renewal_wa.on stays OFF.
#  One line (keeps running if the window closes; its output also in /root/deploy/S1262_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1262kit && \cp -rp /root/deploy/repo/deploy_kits/S1262_NAMIT_INSURANCE_WA /tmp/s1262kit && : > /root/deploy/S1262_install.log && (setsid nohup bash /tmp/s1262kit/install_S1262_NAMIT_INSURANCE_WA.sh > /root/deploy/S1262_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1262_install.log)
# =============================================================================
set -u
KIT="S1262_NAMIT_INSURANCE_WA"
FROM="500176b9f290849c0e4aaef84c6de2bc"; TO="a5bc512f9be7bdb5dc295fb90c8bffb7"; DOOR_PIN="a37f3e6ddeb6cf6225a291c9b37a711d"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
ASVC="${ASVC:-assetapp}"; A_PORT="${A_PORT:-8030}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; CRON="${CRONTAB_CMD:-crontab}"
ADB="${ADB:-$ROOT/assetapp/assets.db}"; LF="$ROOT/assetapp/renewals_one.py"; DOORF="${DOORF:-$ROOT/finance/reception_phone_queue.py}"
CONTROL_RED_MIN="${CONTROL_RED_MIN:-9}"; TAG="# S1262_RENEWAL_WA"
LINE="23 9-20 * * * [ -e /root/finance/_off/ALL_OFF ] || (cd /root/assetapp && TZ=Asia/Kolkata flock -n /tmp/s1262_wa.lock /usr/bin/python3 -B renewals_one.py --wa /root/assetapp/assets.db >> /root/assetapp/renewal_wa.log 2>&1) $TAG"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1262_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; CRONSET=0
BAK="$LF.bak_S1262_${FROM:0:8}"; STG="$ROOT/assetapp/.renewals_one.py.s1262"; CRONB="$ROOT/deploy/crontab_before_S1262_$STAMP.txt"
say() { echo "$@"; }
m5() { md5sum "$1" 2>/dev/null | cut -d' ' -f1; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
alog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$ASVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
cronn() { $CRON -l 2>/dev/null | grep -cF "$TAG"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$STG"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
apy() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 900 "$APY" -u -W ignore -B "$@" 2>&1); }
walk() { apy "$KDIR/walk_s1262_app.py" --live "$ROOT/assetapp" --shared "$ROOT/shared" --files "$1" --door "$DOORF"; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  [ "$CRONSET" = 1 ] && [ -s "$CRONB" ] && $CRON "$CRONB" && say "   the cron table put back ($(cronn) S1262 lines)"
  [ -f "$BAK" ] && \cp -p "$BAK" "$LF"; "$SYSTEMCTL" restart "$ASVC" || true
  say "   renewals_one.py $(m5 "$LF" | cut -c1-8) (expected ${FROM:0:8}); scan app $(wait200 "$A_PORT" /healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ "$(m5 "$KDIR/renewals_one.py")" = "$TO" ] || { say "!! [1/6] the kit's renewals_one.py is not at its TO pin - nothing installed"; exit 1; }
LIVE=$(m5 "$LF")
if [ "$LIVE" = "$TO" ] && [ "$(cronn)" = 1 ]; then say "$KIT: ALREADY INSTALLED (renewals_one.py ${TO:0:8}, the cron line there)"; exit 0; fi
[ "$LIVE" = "$FROM" ] || [ "$LIVE" = "$TO" ] || stop "!! [1/6] $LF is ${LIVE:0:8}, expected ${FROM:0:8} - changed after this kit was built. STOP, nothing installed. Tell Claude."
[ "$(m5 "$DOORF")" = "$DOOR_PIN" ] || stop "!! [1/6] the pharmacy chat's door $DOORF is not there at ${DOOR_PIN:0:8} (kit S1261) - nothing installed. Tell Claude."
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
mkdir -p "$SCR/from" "$SCR/to"
if [ "$LIVE" = "$FROM" ]; then \cp -p "$LF" "$SCR/from/" && apy "$KDIR/make_s1262.py" "$SCR/from" "$SCR/to" "$KDIR/block_s1262.py" | grep -q REBUILT \
  && cmp -s "$SCR/to/renewals_one.py" "$KDIR/renewals_one.py" || stop "!! [2/6] the rebuild from the box's own renewals_one.py does not match the kit's - nothing installed"
else \cp -p "$KDIR/renewals_one.py" "$SCR/to/"; [ -f "$BAK" ] && \cp -p "$BAK" "$SCR/from/renewals_one.py"; fi
for f in "$SCR/to/renewals_one.py" "$KDIR/walk_s1262_app.py"; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$f" || stop "!! [2/6] $(basename "$f") does not compile - nothing installed"; done
say "[2/6] renewals_one.py ${LIVE:0:8}: the kit's file rebuilt from the box's own bytes and equal; the door at ${DOOR_PIN:0:8}; everything compiles"
WK=$(walk "$SCR/to"); FK=$(echo "$WK" | awk '/^FAILS /{print $2}' | tail -1)
[ "${FK:-x}" = 0 ] || { echo "$WK" | grep -E "^RED|Traceback|Error" | head -8 | cut -c1-220; stop "!! [3/6] the walk with the new file: ${FK:-?} red - nothing installed. Send a photo of this screen to Claude."; }
if [ -f "$SCR/from/renewals_one.py" ]; then FO=$(walk "$SCR/from" | awk '/^FAILS /{print $2}' | tail -1)
  [ "${FO:-0}" -ge "$CONTROL_RED_MIN" ] || stop "!! [3/6] the control (the old file) fails ${FO:-?} (at least $CONTROL_RED_MIN expected) - nothing installed"
else FO="(old file already replaced)"; fi
say "[3/6] the walk on the real app with the real door: $(echo "$WK" | awk '/^FAILS /{print $4}' | tail -1) green; the old file (the control) $FO red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walks green; NOTHING written"; exit 0; fi
a0=$(hz "$A_PORT" /healthz); [ "$a0" = 200 ] || stop "!! [4/6] before the install scan app healthz $a0 - nothing installed"
if [ "$LIVE" = "$FROM" ]; then { \cp -p "$LF" "$BAK" && [ "$(m5 "$BAK")" = "$FROM" ]; } || stop "!! [4/6] could not write the backup of renewals_one.py - nothing placed"; fi
$CRON -l > "$CRONB" 2>/dev/null; [ -s "$CRONB" ] || stop "!! [4/6] could not keep the cron table as it is - nothing placed"
PLACING=1
if [ "$LIVE" = "$FROM" ]; then
  { cat "$KDIR/renewals_one.py" > "$STG" && chmod --reference="$LF" "$STG" 2>/dev/null; chown --reference="$LF" "$STG" 2>/dev/null; [ "$(m5 "$STG")" = "$TO" ]; } || restore "staging the file"
  mv -f "$STG" "$LF" && [ "$(m5 "$LF")" = "$TO" ] || restore "the read back of renewals_one.py"; fi
EN=$(cd "$ROOT/assetapp" && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 120 "$APY" -W ignore -B -c "import renewals_one as r; print('loads:', r.S1262, r.VERSION)" 2>&1 | tail -1)
case "$EN" in "loads: S1262 "*) ;; *) restore "the new file does not load: $EN";; esac
{ grep -vF "$TAG" "$CRONB"; echo "$LINE"; } > "$SCR/cron.new" && $CRON "$SCR/cron.new" && CRONSET=1 && [ "$(cronn)" = 1 ] || restore "the cron line"
T0=$(date +%s); "$SYSTEMCTL" restart "$ASVC" || restore "the restart of $ASVC"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c2=$(wait200 "$A_PORT" /healthz); [ "$c2" = 200 ] || restore "scan app healthz $c2 after the restart"
sleep "${NAP:-3}"; bad=$(alog | awk '/Starting gunicorn/{buf=""} {buf=buf $0 "\n"} END{printf "%s", buf}' | grep -iE "NOT mounted|Traceback|S1262" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] renewals_one.py placed ${TO:0:8} (backup $BAK); the cron line added (the table kept as it was in $CRONB); $ASVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST'), healthz $c2, the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
LR=$(cd "$ROOT/assetapp" && PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 120 "$APY" -W ignore -B renewals_one.py --wa-check "$ADB" 2>&1)
echo "$LR" | head -1 | grep -q "^switch " || restore "the live read: $(echo "$LR" | tail -1 | cut -c1-140)"
PLACING=0
say "[5/6] the live read (nothing sent):"
echo "$LR" | sed 's/^/      /'
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). The switch 'Insurance WhatsApp to Namit' is OFF until you tap it on the Switches card:"
say "      https://followup.dr-manoj.in/scanapp/desk/month#s551switches"
say "      Undo: bash $KDIR/undo_s1262.sh"
