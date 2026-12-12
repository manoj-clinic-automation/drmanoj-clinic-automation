#!/bin/bash
# =============================================================================
#  install_S1234_AMIR_MESSAGES.sh · kit S1234 (12-Dec-2026, Sanjeevni session 670) · the owner's OK 17:33 on mock-up v4
#   Amir's WhatsApp messages: the owner's visit report clearer (Done in short lines; Left oldest first with its age; returns on one
#   line; the order's bill and the doctor's differences said in full; the Batch Stock export no longer an item; the last visits in one
#   line); Amir's own copy in Hinglish (the shop's name on top, the day's work, every pending work by section); and, from 10:00, once a
#   day while 5 or more scanned purchase bills wait for Marg entry, one alert to him and one to Amir. Amir's number: setting
#   amir_visit.amir_to, set once through the owner's door POST /finance/amir/visit/amir-number (answered masked, never printed).
#   finance/amir_visit.py 37c591e2 -> 2628b7a6 and finance/amir_day.py f342387e -> eb0984f0: ONE block appended at the end of each,
#   nothing above changed. clinic-finance restarted (owner_notice's five-minute run reads the new amir_visit.py by itself).
#  [3/6] = the walk (20 cases over a copy of the live finance.db) on the old files (the control: it must go red) and the new;
#          four mutants, each red.
#  One line (keeps running if the window closes; its output also in /root/deploy/S1234_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1234kit && \cp -rp /root/deploy/repo/deploy_kits/S1234_AMIR_MESSAGES /tmp/s1234kit && : > /root/deploy/S1234_install.log && (setsid nohup bash /tmp/s1234kit/install_S1234_AMIR_MESSAGES.sh > /root/deploy/S1234_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1234_install.log)
#  (DRY=1 before bash: every gate, the walk, the control and the mutants on copies; NOTHING written.)
# =============================================================================
set -u
KIT="S1234_AMIR_MESSAGES"
KDIR="$(cd "$(dirname "$0")" && pwd)"
APY="${APY:-/usr/bin/python3}"; VPY="${VPY:-/root/wa/venv/bin/python3}"
ROOT="${ROOT:-/root}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
LIVE_DB="${LIVE_DB:-$ROOT/finance/finance.db}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVCS=(clinic-finance)
FILES=(amir_visit.py amir_day.py); declare -A FROM=([amir_visit.py]=37c591e2 [amir_day.py]=f342387e)
CONTROL_RED_MIN="${CONTROL_RED_MIN:-5}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1234_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="finance/$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD "$1" "$2"; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:$1$2"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else for s in "${SVCS[@]}"; do journalctl -u "$s" --since "@$T0" --no-pager 2>/dev/null; done; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz "$1" "$2"); [ "$h" = 200 ] && break; done; echo "$h"; }
restart() { for s in "${SVCS[@]}"; do "$SYSTEMCTL" restart "$s" || return 1; done; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { for f in "${FILES[@]}"; do rm -f "$ROOT/finance/.$f.s1234"; done; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  ROOT="$ROOT" SYSTEMCTL="$SYSTEMCTL" NORESTART=1 bash "$KDIR/undo_s1234.sh" 2>&1 | sed 's/^/   /'
  restart || true
  for f in "${FILES[@]}"; do say "   $f $( [ "$(m5 "$ROOT/finance/$f" | cut -c1-8)" = "${FROM[$f]}" ] && echo "back at ${FROM[$f]}" || echo 'NOT BACK')"; done
  say "   restarted: finance $(wait200 8106 /finance/healthz). Send a photo of this screen to Claude."
  release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
copydb() { (cd /tmp && "$VPY" -c "import sqlite3,sys; s=sqlite3.connect('file:%s?mode=ro' % sys.argv[1], uri=True); d=sqlite3.connect(sys.argv[2]); s.backup(d); d.close(); s.close()" "$1" "$2" >/dev/null 2>&1); [ -s "$2" ]; }
layout() { mkdir -p "$1"; \cp -p "$ROOT"/finance/*.py "$ROOT"/finance/*.json "$1/" 2>/dev/null; }
pyr() { (cd /tmp && PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" PYTHONHASHSEED=0 TZ=Asia/Kolkata timeout 600 "$VPY" -u -W ignore -B "$@" 2>&1); }
walk() { \cp -p "$SCR/w.db" "$SCR/w_$(basename "$1").db" && pyr "$KDIR/walk_s1234.py" "$1" "$SCR/w_$(basename "$1").db"; rm -f "$SCR/w_$(basename "$1").db"; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for f in "${FILES[@]}"; do [ "$(m5 "$KDIR/to/$f")" = "$(to_of "$f")" ] || { say "!! [1/6] the kit's $f is not at its TO pin - nothing installed"; exit 1; }; done
if [ "$(m5 "$ROOT/finance/amir_visit.py")" = "$(to_of amir_visit.py)" ] && [ "$(m5 "$ROOT/finance/amir_day.py")" = "$(to_of amir_day.py)" ]; then
  say "$KIT: ALREADY INSTALLED - amir_visit.py and amir_day.py at their TO pins."; exit 0; fi
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
for f in "${FILES[@]}"; do
  [ -s "$ROOT/finance/$f" ] || stop "!! [2/6] $ROOT/finance/$f is not there - STOP, nothing installed."
  [ "$(m5 "$ROOT/finance/$f" | cut -c1-8)" = "${FROM[$f]}" ] || stop "!! [2/6] $ROOT/finance/$f is $(m5 "$ROOT/finance/$f" | cut -c1-8), not ${FROM[$f]} - changed after this kit was built. STOP, nothing installed. Tell Claude."
done
for p in "$APY" "$VPY"; do for f in to/amir_visit.py to/amir_day.py walk_s1234.py mutate_s1234.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$p" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile on $p - nothing installed"; done; done
[ -s "$LIVE_DB" ] || stop "!! [2/6] finance.db is not there - nothing installed. Tell Claude."
say "[2/6] amir_visit.py read at its pin 37c591e2, amir_day.py at f342387e; the kit compiles on both pythons"
layout "$SCR/old"; layout "$SCR/new"; for f in "${FILES[@]}"; do \cp -p "$KDIR/to/$f" "$SCR/new/"; done
copydb "$LIVE_DB" "$SCR/w.db" || stop "!! [3/6] no copy of finance.db - nothing installed"
WN=$(walk "$SCR/new"); WO=$(walk "$SCR/old")
FN=$(echo "$WN" | awk '/^FAILS /{print $2}' | tail -1); FO=$(echo "$WO" | awk '/^FAILS /{print $2}' | tail -1)
[ "${FN:-x}" = 0 ] || { echo "$WN" | grep -E "^FAIL|Traceback|Error" | head -6 | cut -c1-220; stop "!! [3/6] the walk on the new files: ${FN:-?} case(s) red - nothing installed. Send a photo of this screen to Claude."; }
[ "${FO:-0}" -ge "$CONTROL_RED_MIN" ] || stop "!! [3/6] the control: the old files fail ${FO:-?} cases (at least $CONTROL_RED_MIN expected) - nothing installed"
MUTS="${MUTANTS:-m1 m2 m3 m4}"; NMUT=$(echo $MUTS | wc -w)       # MUTANTS: the rehearsal on a made-up root only
MR=""; nred=0; for m in $MUTS; do rm -rf "${SCR:?}/${m:?}"; \cp -rp "$SCR/new" "$SCR/$m"; pyr "$KDIR/mutate_s1234.py" "$SCR/$m" $m >/dev/null || stop "!! [3/6] mutant $m could not be made - nothing installed"
  F=$(walk "$SCR/$m" | awk '/^FAILS /{print $2}' | tail -1); MR="$MR $m:$F"; [ "${F:-0}" -ge 1 ] && nred=$((nred+1)); rm -rf "${SCR:?}/${m:?}"; done
[ "$nred" = "$NMUT" ] && [ "$NMUT" -ge 1 ] || stop "!! [3/6] the control: only $nred of $NMUT mutants went red ($MR) - nothing installed"
rm -f "$SCR/w.db"
say "[3/6] the walk: new $(echo "$WN" | awk '/^WALK /{print $2}') green, the old files $FO red (the control); mutants$MR all red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk, the control and the mutants green; NOTHING written"; exit 0; fi
f0=$(hz 8106 /finance/healthz); [ "$f0" = 200 ] || stop "!! [4/6] before the install finance $f0 - nothing installed"
for f in "${FILES[@]}"; do N="$ROOT/finance/$f"; B="$N.bak_S1234_${FROM[$f]}"; STG="$ROOT/finance/.$f.s1234"
  \cp -p "$N" "$B" && [ "$(m5 "$B" | cut -c1-8)" = "${FROM[$f]}" ] || stop "!! [4/6] could not back up $f - nothing placed"
  { cat "$KDIR/to/$f" > "$STG" && chmod --reference="$N" "$STG" 2>/dev/null; chown --reference="$N" "$STG" 2>/dev/null; [ "$(m5 "$STG")" = "$(to_of "$f")" ]; } || stop "!! [4/6] could not stage $f - nothing placed"
done
PLACING=1
for f in "${FILES[@]}"; do mv -f "$ROOT/finance/.$f.s1234" "$ROOT/finance/$f" || restore "the rename of $f"; [ "$(m5 "$ROOT/finance/$f")" = "$(to_of "$f")" ] || restore "the read back of $f"; done
T0=$(date +%s); restart || restore "a restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200 8106 /finance/healthz); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback|amir_day NOT|amir_visit NOT" | head -3)
[ -z "$bad" ] || restore "a service log after the restart: $(echo "$bad" | head -1 | cut -c1-120)"
say "[4/6] amir_visit.py and amir_day.py placed (backups .bak_S1234_<pin>), read back at their TO pins; clinic-finance restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the log clean"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
LR=$( (cd "$ROOT/finance" && PYTHONPATH="$ROOT/shared:$ROOT/marg_ingest" PYTHONPYCACHEPREFIX="$SCR/pyc" "$VPY" -W ignore -B -c "import amir_visit as V, amir_day as D; print('LOADED', callable(getattr(V, 'amir_text', None)) and callable(getattr(V, 'save_amir_to', None)) and callable(getattr(D, 's1234_amir_number', None)))" 2>&1) )
echo "$LR" | grep -q "^LOADED True" || restore "the placed modules do not load: $(echo "$LR" | tail -1 | cut -c1-120)"
say "[5/6] the placed amir_visit.py and amir_day.py load with the new messages and the owner's door"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1234.sh"
