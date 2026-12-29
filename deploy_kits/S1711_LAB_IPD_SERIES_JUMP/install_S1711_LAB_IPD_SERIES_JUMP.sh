#!/bin/bash
# =============================================================================
#  install_S1711_LAB_IPD_SERIES_JUMP.sh . NK Pathology, session 810, 29-Dec-2026 -- S1710 listed two right numbers (6108, 6118 of 23-Dec) as
#  'ahead of the series': the hospital's numbering jumped 4442 -> 5041 -> 6007 in 18-21 Dec. A listed 'ahead' number is now judged again
#  against today's series, and the series' top needs one neighbour within 150 (not two within 100).
#  /root/finance/lab_ipdseq.py c7601964 -> TO_PINS. Restarts clinic-finance. Off: touch /root/labdata/_off/IPDSEQ_OFF
#  Proof: walk_s1711 (the 29-Dec numbers, 12 checks; S1710's file red), walk_s1710 23/23 on the new file.
# =============================================================================
set -u
KIT="S1711_LAB_IPD_SERIES_JUMP"
KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; FPY="${FPY:-/usr/bin/python3}"; LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"
SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"; F="lab_ipdseq.py"; FROM=c7601964; TOOK_LOCK=0; PLACING=0
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1711_inst_$STAMP"; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:8106/finance/healthz"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 20 -w '%{http_code}' "http://127.0.0.1:8106$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$SVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
trap 'rm -f "$FIN/.$F.s1711"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null' EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; say "!! RED after placing ($1) - putting it back"; FIN="$FIN" SYSTEMCTL="$SYSTEMCTL" SVC="$SVC" bash "$KDIR/undo_s1711.sh" 2>&1 | sed 's/^/   /'
  say "   finance $(wait200). Send a photo of this screen to Claude."; release_lock; exit 1; }
trap 'if [ "$PLACING" = 1 ]; then restore "interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1' HUP INT TERM
pyw() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout "${WT:-600}" "$FPY" -W ignore -B "$@" 2>&1); }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/5] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/5] KIT_ID.txt names another kit - nothing installed"; exit 1; }
[ "$(m5 "$KDIR/to/$F")" = "$(to_of $F)" ] || { say "!! [1/5] the kit's $F is not at its TO pin - nothing installed"; exit 1; }
[ "$(m5 "$FIN/$F")" = "$(to_of $F)" ] && { say "$KIT: ALREADY INSTALLED."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/5] DRY RUN: kit gates green; no lock"
else for _t in $(seq 1 40); do mkdir "$LOCK" 2>/dev/null && { TOOK_LOCK=1; break; }; sleep "${LOCKNAP:-15}"; done
  [ "$TOOK_LOCK" = 1 ] || { say "!! [1/5] another build holds the lock $LOCK - nothing installed. Run it again in five minutes."; exit 3; }
  echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/5] kit gates green; the build lock taken by $KIT"; fi
[ "$(m5 "$FIN/$F" | cut -c1-8)" = "$FROM" ] || stop "!! [2/5] $FIN/$F is $(m5 "$FIN/$F" | cut -c1-8), not $FROM - STOP, nothing installed. Tell Claude."
[ "$(m5 "$KDIR/was/$F")" = "$(m5 "$FIN/$F")" ] || stop "!! [2/5] the kit's was/$F is not the live file - nothing installed"
for p in "lab_door.py 178b28ea" "lab_journey.py 3afc44ab" "lab_staff.py e750b91a"; do set -- $p
  [ "$(m5 "$FIN/$1" | cut -c1-8)" = "$2" ] || stop "!! [2/5] $FIN/$1 is not at $2 - STOP, nothing installed. Tell Claude."; done
f0=$(hz); [ "$f0" = 200 ] || stop "!! [2/5] finance answers $f0 before the install - nothing installed"
mkdir -p "$SCR/live" "$SCR/new" && \cp -p "$FIN"/*.py "$SCR/live/" && \cp -p "$FIN"/*.py "$SCR/new/" && \cp -p "$LAB/lab_reader.py" "$SCR/live/" && \cp -p "$LAB/lab_reader.py" "$SCR/new/" \
  && \cp -p "$KDIR/to/$F" "$SCR/new/$F" || stop "!! [2/5] could not lay out the walk folder"
for f in to/$F walk_s1711.py walk_s1710.py; do PYTHONPYCACHEPREFIX="$SCR/pyc" "$FPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/5] $f does not compile - nothing installed"; done
say "[2/5] $F at $FROM, the files it stands on at their pins; finance $f0; the kit compiles"
W1=$(pyw "$KDIR/walk_s1711.py" "$SCR/new" | grep "^WALK" | tail -1); [ "$W1" = "WALK 12/12" ] || stop "!! [3/5] the walk on the 29-Dec numbers: $W1 - nothing installed"
C1=$(pyw "$KDIR/walk_s1711.py" "$SCR/live" | grep "^WALK" | tail -1); [ "$C1" != "WALK 12/12" ] || stop "!! [3/5] the control (the live file) did not go red: $C1 - nothing installed"
W2=$(pyw "$KDIR/walk_s1710.py" "$SCR/new" "$SCR/live" | grep "^WALK" | tail -1); [ "$W2" = "WALK 23/23" ] || stop "!! [3/5] S1710's walk on the new file: $W2 - nothing installed"
say "[3/5] on the 29-Dec numbers: $W1; its control (the live file) red ($C1); S1710's walk on the new file: $W2"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate and the walks green; NOTHING written"; exit 0; fi
PLACING=1
b="$FIN/$F.bak_S1711_$FROM"; cp -p "$FIN/$F" "$b" && chmod 600 "$b" || restore "the backup of $F"
tmp="$FIN/.$F.s1711"; { cat "$KDIR/to/$F" > "$tmp" && chmod --reference="$FIN/$F" "$tmp" && chown --reference="$FIN/$F" "$tmp" && mv -f "$tmp" "$FIN/$F"; } || restore "placing $F"
[ "$(m5 "$FIN/$F")" = "$(to_of $F)" ] || restore "the read back of $F"
T0=$(date +%s); "$SYSTEMCTL" restart "$SVC" || restore "the restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/5]"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
DD=""; for d in /finance/lab/pending /finance/lab/r /finance/lab/me; do x=$(door "$d"); DD="$DD$x "; case "$x" in 302|401|403) ;; *) restore "$d answers $x to an unsigned caller";; esac; done
sleep "${NAP:-6}"; bad=$(flog | grep -iE "lab_ipdseq|is not mounted|NOT mounted" | grep -iE "error|not mounted|Traceback" | head -2)
[ -z "$bad" ] || restore "the service log: $(echo "$bad" | head -1 | cut -c1-140)"
say "[4/5] $F placed (backup .bak_S1711_$FROM), read back; $SVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); the pages closed to an unsigned caller ($DD); the log clean"
PLACING=0
say "[5/5] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash $KDIR/undo_s1711.sh"
