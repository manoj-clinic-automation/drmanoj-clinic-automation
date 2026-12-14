#!/bin/bash
# =============================================================================
#  install_S1323_KAL_PORTAL_HOME_BAR.sh · kit S1323 (14-Dec-2026, Sanjeevni session 687) · the parent's ask parent_S697_bhawna_home_sanjeevni,
#   his word 09:39. Kal ka hisaab (/finance/darpan/kal) gets the fixed green 'Portal home' bar at the top (his FINAL mock-up
#   M2RCeCApPEmLUaUe96GUxZ, board 'Inside any page'), so Dr Bhawna -- and anyone who opens it from the portal -- can always get back home.
#   finance/darpan_kal.html   3120d547 -> TO : one style block + one bar line; nothing else in the page changes (the walk proves it).
#  The page is read from disk on every request: no restart.
#  [3/6] = the walk (7 checks, file only) on the new page and on the old one (the control); four mutants, each red.
#  One line (keeps running if the window closes; its output also in /root/deploy/S1323_KAL_PORTAL_HOME_BAR_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1323kit && \cp -rp /root/deploy/repo/deploy_kits/S1323_KAL_PORTAL_HOME_BAR /tmp/s1323kit && : > /root/deploy/S1323_KAL_PORTAL_HOME_BAR_install.log && (setsid nohup bash /tmp/s1323kit/install_S1323_KAL_PORTAL_HOME_BAR.sh > /root/deploy/S1323_KAL_PORTAL_HOME_BAR_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1323_KAL_PORTAL_HOME_BAR_install.log)
#  (DRY=1 before bash: every gate, the walk, the control and the mutants on copies; NOTHING written.)
#  Undo: bash /root/deploy/repo/deploy_kits/S1323_KAL_PORTAL_HOME_BAR/undo_s1323.sh
# =============================================================================
KIT="S1323_KAL_PORTAL_HOME_BAR"; FILE="darpan_kal.html"; FROM=3120d547; WALK="walk_s1323.py"; MUTATE="mutate_s1323.py"
MUTANTS="m1_not_fixed m2_wrong_link m3_over_sheet m4_page_touched"; CONTROL_RED_MIN="${CONTROL_RED_MIN:-6}"
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1323_inst_$STAMP"; TOOK_LOCK=0; PLACING=0
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_pin() { awk -v f="finance/$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$ROOT/finance/.$FILE.s1323"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  ROOT="$ROOT" bash "$KDIR/undo_s1323.sh" 2>&1 | sed 's/^/   /'
  say "   $FILE $( [ "$(m5 "$ROOT/finance/$FILE" | cut -c1-8)" = $FROM ] && echo back || echo 'NOT BACK'). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
pyr() { (cd /tmp && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 300 "$APY" -I -W ignore -B "$@" 2>&1); }
reds() { echo "$1" | awk '/^WALK /{split($2,a,"/"); print a[2]-a[1]}' | tail -1; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ "$(m5 "$KDIR/to/$FILE")" = "$(to_pin "$FILE")" ] || { say "!! [1/6] the kit's $FILE is not at its TO pin - nothing installed"; exit 1; }
if [ "$(m5 "$ROOT/finance/$FILE")" = "$(to_pin "$FILE")" ]; then say "$KIT: ALREADY INSTALLED - $FILE at its TO pin."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
[ -s "$ROOT/finance/$FILE" ] || stop "!! [2/6] $ROOT/finance/$FILE is not there - STOP, nothing installed."
[ "$(m5 "$ROOT/finance/$FILE" | cut -c1-8)" = "$FROM" ] || stop "!! [2/6] $FILE is $(m5 "$ROOT/finance/$FILE" | cut -c1-8), not $FROM - changed after this kit was built. STOP, nothing installed. Tell Claude."
for f in "$WALK" "$MUTATE"; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$APY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $APY - nothing installed"; done
say "[2/6] $FILE read at its pin; the kit compiles on $APY"
\cp -p "$ROOT/finance/$FILE" "$SCR/old.html"
WN=$(pyr "$KDIR/$WALK" "$KDIR/to/$FILE" "$SCR/old.html"); WO=$(pyr "$KDIR/$WALK" "$SCR/old.html" "$SCR/old.html")
RN=$(reds "$WN"); RO=$(reds "$WO")
[ "${RN:-x}" = 0 ] || { echo "$WN" | grep -E "^RED|Traceback|Error" | head -6 | cut -c1-220; stop "!! [3/6] the walk on the new page: ${RN:-?} check(s) red - nothing installed. Send a photo of this screen to Claude."; }
[ "${RO:-0}" -ge "$CONTROL_RED_MIN" ] || stop "!! [3/6] the control: the old page fails ${RO:-?} checks (at least $CONTROL_RED_MIN expected) - nothing installed"
MR=""; nred=0; NMUT=0; pyr "$KDIR/$MUTATE" "$KDIR/to/$FILE" "$SCR/mut" >/dev/null || stop "!! [3/6] the mutants could not be made - nothing installed"
for m in $MUTANTS; do NMUT=$((NMUT+1)); F=$(reds "$(pyr "$KDIR/$WALK" "$SCR/mut/$m.html" "$SCR/old.html")"); MR="$MR ${m%%_*}:$F"; [ "${F:-0}" -ge 1 ] && nred=$((nred+1)); done
[ "$nred" = "$NMUT" ] || stop "!! [3/6] the control: only $nred of $NMUT mutants went red ($MR) - nothing installed"
say "[3/6] the walk: new $(echo "$WN" | awk '/^WALK /{print $2}' | tail -1) green, the old page $RO red (the control); mutants$MR all red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk, the control and the mutants green; NOTHING written"; exit 0; fi
f0=$(hz 8106 /finance/healthz); [ "$f0" = 200 ] || stop "!! [4/6] before the install finance $f0 - nothing installed"
\cp -p "$ROOT/finance/$FILE" "$ROOT/finance/$FILE.bak_S1323_$FROM" && [ "$(m5 "$ROOT/finance/$FILE.bak_S1323_$FROM" | cut -c1-8)" = "$FROM" ] || stop "!! [4/6] could not back up $FILE - nothing placed"
STG="$ROOT/finance/.$FILE.s1323"; REF="$ROOT/finance/$FILE"
{ cat "$KDIR/to/$FILE" > "$STG" && chmod --reference="$REF" "$STG" 2>/dev/null; chown --reference="$REF" "$STG" 2>/dev/null; [ "$(m5 "$STG")" = "$(to_pin "$FILE")" ]; } || stop "!! [4/6] could not stage $FILE - nothing placed"
PLACING=1
mv -f "$STG" "$ROOT/finance/$FILE" || restore "the rename of $FILE"; [ "$(m5 "$ROOT/finance/$FILE")" = "$(to_pin "$FILE")" ] || restore "the read back of $FILE"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
say "[4/6] $FILE placed (backup .bak_S1323_$FROM), read back at its TO pin; no restart (the page is read on every request)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
c1=$(hz 8106 /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after placing"
LW=$(pyr "$KDIR/$WALK" "$ROOT/finance/$FILE" "$ROOT/finance/$FILE.bak_S1323_$FROM"); [ "$(reds "$LW")" = 0 ] || restore "the walk on the placed page"
PLACING=0
say "[5/6] the placed page walks $(echo "$LW" | awk '/^WALK /{print $2}' | tail -1) green; finance $c1"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1323.sh"
