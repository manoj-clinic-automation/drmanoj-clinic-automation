#!/bin/bash
# =============================================================================
#  install_S1725_CONSOLE_MISSED_ONLY.sh . kit S1725 (29-Dec-2026, the parent, session 816) . the Call Console faster.
#   /portal/console built the whole staff page (WhatsApp tab, Handled today, the follow-up rows) only to take its missed-call
#   rows. Now it asks for the missed-call rows alone; every row and the whole page stay exactly as today (the walk proves it
#   on the live data, read only). The home feed and the phone alert read the same rows and get faster too.
#  Files: /root/portal/calls_staff.py (build_lists gains need="missed") . /root/portal/call_list_page.py (waiting asks for it).
#  No data step. About two minutes; restarts clinic-portal once.
#  One word from the phone:  publish S1725   (DRY=1 before bash: gates and walk only.)
#  Undo: bash /root/deploy/repo/deploy_kits/S1725_CONSOLE_MISSED_ONLY/undo_s1725.sh
# =============================================================================
KIT="S1725_CONSOLE_MISSED_ONLY"; FILES="calls_staff.py call_list_page.py"
VPY="${VPY:-/root/wa/venv/bin/python3}"; CONTROL_RED_MIN="${CONTROL_RED_MIN:-4}"
set -u
KDIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="${ROOT:-/root}"; PD="$ROOT/portal"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; PSVC="${PSVC:-clinic-portal}"; PPORT="${PPORT:-8099}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1725_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
from_of() { awk -v f="portal/$1" '$2==f{print substr($1,1,8)}' "$KDIR/FROM_PINS.md5"; }
to_of() { awk -v f="portal/$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$PSVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { for f in $FILES; do rm -f "$PD/.$f.s1725"; done; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  ROOT="$ROOT" SYSTEMCTL="$SYSTEMCTL" NORESTART=1 bash "$KDIR/undo_s1725.sh" 2>&1 | sed 's/^/   /'
  "$SYSTEMCTL" restart "$PSVC" || true
  back=yes; for f in $FILES; do [ "$(m5 "$PD/$f" | cut -c1-8)" = "$(from_of "$f")" ] || back=NO; done
  say "   both files back: $back; restarted: portal $(wait200 "$PPORT" /portal/health). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
pyw() { (cd /tmp && TMPDIR="$SCR" PYTHONDONTWRITEBYTECODE=1 PYTHONPYCACHEPREFIX="$SCR/pyc" S1725_PORTAL="$PD" TZ=Asia/Kolkata nice -n 10 timeout 600 "$VPY" -B -W ignore "$KDIR/walk_s1725.py" "$@" 2>&1); }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/5] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for f in $FILES; do [ "$(m5 "$KDIR/to/$f")" = "$(to_of "$f")" ] || { say "!! [1/5] the kit's $f is not at its TO pin - nothing installed"; exit 1; }; done
inst=0; for f in $FILES; do [ "$(m5 "$PD/$f")" = "$(to_of "$f")" ] && inst=$((inst+1)); done
[ "$inst" = 2 ] && { say "$KIT: ALREADY INSTALLED - both files at their TO pins."; exit 0; }
mkdir -p "$SCR/ov" "$SCR/live" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/5] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/5] kit gates green; the build lock taken by $KIT"
else say "!! [1/5] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for f in $FILES; do
  [ "$(m5 "$PD/$f" | cut -c1-8)" = "$(from_of "$f")" ] || stop "!! [2/5] $f is $(m5 "$PD/$f" | cut -c1-8), not $(from_of "$f") - changed after this kit was built. STOP, nothing installed. Tell Claude."
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$VPY" -W ignore -m py_compile "$KDIR/to/$f" || stop "!! [2/5] $f does not compile on $VPY - nothing installed"
  \cp -p "$KDIR/to/$f" "$SCR/ov/"
done
PYTHONPYCACHEPREFIX="$SCR/pyc" "$VPY" -W ignore -m py_compile "$KDIR/walk_s1725.py" || stop "!! [2/5] the walk does not compile - nothing installed"
say "[2/5] the live calls_staff.py and call_list_page.py read at their FROM pins; the kit compiles on $VPY"
say "[3/5] the walk: the Call Console on the live data, read only, eight moments of three days (a minute or two; nothing is written) ..."
WN=$(pyw "$SCR/ov"); WO=$(pyw "$SCR/live")
echo "$WN" | grep -E "^(PASS|FAIL) W0[456]" | cut -c1-160 | sed 's/^/   /'
TOT=$(echo "$WN" | grep -oE "^RESULT S1725 [0-9]+/[0-9]+$" | awk '{print $3}')
case "$TOT" in ""|*/*) :;; esac
G=${TOT%/*}; N=${TOT#*/}
{ [ -n "$TOT" ] && [ "$G" = "$N" ] && [ "${N:-0}" -ge 6 ]; } || { echo "$WN" | grep -E "FAIL|Error" | head -6 | cut -c1-220; stop "!! [3/5] the walk on the new files is not green (${TOT:-no result}) - nothing installed. Send a photo of this screen to Claude."; }
RO=$(echo "$WO" | grep -c "^FAIL")
[ "${RO:-0}" -ge "$CONTROL_RED_MIN" ] || stop "!! [3/5] the control: the live files fail ${RO:-?} checks (at least $CONTROL_RED_MIN expected) - nothing installed"
say "[3/5] the walk: new $TOT green (every missed-call row and the whole page equal, character for character), the live files $RO red (the control)"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
p0=$(hz "$PPORT" /portal/health); [ "$p0" = 200 ] || stop "!! [4/5] before the install portal $p0 - nothing installed"
for f in $FILES; do
  b="$PD/$f.bak_S1725_$(from_of "$f")"
  \cp -p "$PD/$f" "$b" && [ "$(m5 "$b" | cut -c1-8)" = "$(from_of "$f")" ] || stop "!! [4/5] could not back up $f - nothing placed"
  STG="$PD/.$f.s1725"; { cat "$KDIR/to/$f" > "$STG" && chmod --reference="$PD/$f" "$STG" 2>/dev/null; chown --reference="$PD/$f" "$STG" 2>/dev/null; [ "$(m5 "$STG")" = "$(to_of "$f")" ]; } || stop "!! [4/5] could not stage $f - nothing placed"
done
PLACING=1
for f in $FILES; do mv -f "$PD/.$f.s1725" "$PD/$f" || restore "the rename of $f"; [ "$(m5 "$PD/$f")" = "$(to_of "$f")" ] || restore "the read back of $f"; done
T0=$(date +%s); "$SYSTEMCTL" restart "$PSVC" || restore "a restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/5]"
c1=$(wait200 "$PPORT" /portal/health); [ "$c1" = 200 ] || restore "portal health $c1 after the restart"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback|S1725" | head -3)
[ -z "$bad" ] || restore "the portal's log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/5] both files placed (backups *.bak_S1725_<from>), read back at their TO pins; clinic-portal restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (portal $c1); the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/5]"
grep -q 'need="missed"' "$PD/call_list_page.py" || restore "the read in place: call_list_page.py does not ask for the missed rows"
h=$(hz "$PPORT" /portal/console); case "$h" in 404|000|5*) restore "/portal/console answers $h";; esac
PLACING=0
say "[5/5] the installed files carry S1725 . /portal/console answers a visitor with no login ($h)"
say "$KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). The Call Console now reads only the missed-call rows it shows. Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1725.sh"
