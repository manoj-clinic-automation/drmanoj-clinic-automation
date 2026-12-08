#!/bin/bash
# =============================================================================
#  install_S1198_LAB_STAFF_APP.sh . kit S1198 (08-Dec-2026, NK Pathology session 661; his OK 20:24 on the mock-up).
#   K3, the lab staff app -- installed with the staff SWITCHED OFF (lab.staff.on = 0): the owner sees every page now;
#   Ranjeet and Sukhveer see it only when it is switched on, after lab.db is in the nightly backup (plan s5).
#   /root/finance/lab_door.py a6e67c73 (S1194) -> TO (one appended block mounting lab_staff.py on its blueprint);
#   NEW /root/finance/lab_staff.py + lab_logo.png. lab_discharge.py is NOT touched (must be at S1196's 70715951).
#   Data step: lab.db gains two tables of its own (lab_answer, lab_discharge -- CREATE IF NOT EXISTS); finance settings
#   lab.staff.on 0 . lab.staff.logins ranjeet,sukhveer . lab.staff.since <today> . lab.staff.uhid_per_day 3 .
#   lab.staff.register_per_day 2 (INSERT OR IGNORE -- an existing value is never overwritten). Restart clinic-finance.
#  [3/6] = the walk on a made-up lab.db (31 checks) + the control (8 mutants red).
#  [5/6] = on a COPY of the live lab.db in this install's scratch: the shapes proven from the data, every page drawn,
#          one discharge stamped and cancelled on the copy; counts, company names and ref-no SHAPES only.
#  One line (keeps running if the window closes; its output also in /root/deploy/S1198_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1198kit && \cp -rp /root/deploy/repo/deploy_kits/S1198_LAB_STAFF_APP /tmp/s1198kit && : > /root/deploy/S1198_install.log && (setsid nohup bash /tmp/s1198kit/install_S1198_LAB_STAFF_APP.sh > /root/deploy/S1198_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1198_install.log)
# =============================================================================
set -u
KIT="S1198_LAB_STAFF_APP"
KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; FPY="${FPY:-/usr/bin/python3}"; FDB="${FDB:-$FIN/finance.db}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
FROM="a6e67c73"; F="$FIN/lab_door.py"; BAK="$FIN/lab_door.py.bak_S1198_$FROM"
WALK_MIN="${WALK_MIN:-31}"; CONTROL_MIN="${CONTROL_MIN:-8}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1198_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:8106/finance/healthz"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 20 -w '%{http_code}' -H "X-Finance-Cron: $TOK" "http://127.0.0.1:8106$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$SVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$FIN/.lab_door.py.s1198" "$FIN/.lab_staff.py.s1198" "$FIN/.lab_logo.png.s1198"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  FIN="$FIN" SYSTEMCTL="$SYSTEMCTL" SVC="$SVC" bash "$KDIR/undo_s1198.sh" 2>&1 | sed 's/^/   /'
  say "   finance $(wait200). Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
walk() { (cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 300 "$FPY" -u -W ignore -B "$KDIR/walk_s1198.py" "$KDIR/to" ${1:-} 2>&1); }
place() { # $1 kit file, $2 target, $3 mode
  { cat "$KDIR/to/$1" > "$FIN/.$1.s1198" && chmod "$3" "$FIN/.$1.s1198" && mv -f "$FIN/.$1.s1198" "$2"; } || restore "placing $1"
  [ "$(m5 "$2")" = "$(to_of "finance/$1")" ] || restore "the read back of $1"; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for f in lab_door.py lab_staff.py lab_logo.png lab_discharge.py; do
  [ "$(m5 "$KDIR/to/$f")" = "$(to_of "finance/$f")" ] || { say "!! [1/6] the kit's $f is not at its TO pin - nothing installed"; exit 1; }; done
[ "$(m5 "$F")" = "$(to_of finance/lab_door.py)" ] && [ "$(m5 "$FIN/lab_staff.py")" = "$(to_of finance/lab_staff.py)" ] && { say "$KIT: ALREADY INSTALLED."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
[ "$(m5 "$F" | cut -c1-8)" = "$FROM" ] || stop "!! [2/6] $F is $(m5 "$F" | cut -c1-8), not $FROM - STOP, nothing installed. Tell Claude."
[ "$(m5 "$FIN/lab_discharge.py")" = "$(to_of finance/lab_discharge.py)" ] || stop "!! [2/6] lab_discharge.py is not at S1196's TO - STOP, nothing installed. Tell Claude."
[ -e "$FIN/lab_staff.py" ] && stop "!! [2/6] $FIN/lab_staff.py already exists (not this kit's) - STOP, nothing installed. Tell Claude."
[ -s "$LAB/lab.db" ] || stop "!! [2/6] $LAB/lab.db is not there - STOP, nothing installed. Tell Claude."
[ -s "$FDB" ] || stop "!! [2/6] $FDB is not there - STOP, nothing installed. Tell Claude."
SU=$("$SYSTEMCTL" show -p User "$SVC" 2>/dev/null | sed -n 's/^User=//p')
[ -z "$SU" ] || [ "$SU" = root ] || stop "!! [2/6] $SVC runs as '$SU', not root - it could not write lab.db (mode 600). Tell Claude."
TOK=$("$SYSTEMCTL" show -p Environment "$SVC" 2>/dev/null | tr ' ' '\n' | sed -n 's/^FINANCE_CRON_TOKEN=//p')
[ -n "$TOK" ] || [ -n "${DOOR_CMD:-}" ] || stop "!! [2/6] the finance service's cron token could not be read - nothing installed. Tell Claude."
f0=$(hz); [ "$f0" = 200 ] || stop "!! [2/6] finance answers $f0 before the install - nothing installed"
for f in to/lab_door.py to/lab_staff.py walk_s1198.py live_s1198.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$FPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile - nothing installed"; done
say "[2/6] lab_door.py at $FROM; lab_discharge.py at S1196's TO; lab.db and finance.db there; $SVC runs as ${SU:-root}; finance $f0; the kit compiles"
nred=0; W0=""; for m in gate today rcpt reuse cancel24 json fy register; do R=$(walk $m | tail -1); W0="$W0 $m:${R#WALK }"
  case "$R" in "WALK "*) a=${R#WALK }; [ "${a%%/*}" != "${a#*/}" ] && nred=$((nred+1)) || true;; *) nred=$((nred+1));; esac; done
[ "$nred" -ge "$CONTROL_MIN" ] || stop "!! [3/6] the control: only $nred of 8 mutants went red ($W0) - nothing installed"
W1=$(walk); R1=$(echo "$W1" | tail -1)
case "$R1" in "WALK "*) a=${R1#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ] || { echo "$W1" | grep -E "^RED" | head -8 | cut -c1-260; stop "!! [3/6] the walk: $R1 - nothing installed"; };;
  *) echo "$W1" | tail -4 | cut -c1-220; stop "!! [3/6] the walk did not finish: $R1 - nothing installed";; esac
say "[3/6] the walk on a made-up lab.db (the real mount, the clock frozen): $R1; the control: $nred of 8 mutants red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
PLACING=1
cp -p "$F" "$BAK" || restore "the backup"
place lab_staff.py "$FIN/lab_staff.py" 644
place lab_logo.png "$FIN/lab_logo.png" 644
place lab_door.py "$F" 644
D=$(cd /tmp && PYTHONPYCACHEPREFIX="$SCR/pyc" "$FPY" -W ignore -B - "$FIN" "$LAB/lab.db" "$FDB" 2>&1 <<'PY'
import datetime as dt, sqlite3, sys
sys.path.insert(0, sys.argv[1])
import lab_staff as LS
c = LS.con_rw(sys.argv[2]); n = [r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE name IN ('lab_answer','lab_discharge')")]; c.close()
f = sqlite3.connect(sys.argv[3], timeout=30); f.execute("PRAGMA busy_timeout=30000")
day = dt.datetime.now(dt.timezone(dt.timedelta(hours=5, minutes=30))).date().isoformat()
for k, v in (("lab.staff.on", "0"), ("lab.staff.logins", "ranjeet,sukhveer"), ("lab.staff.since", day), ("lab.staff.uhid_per_day", "3"), ("lab.staff.register_per_day", "2")):
    f.execute("INSERT OR IGNORE INTO setting (key, value, note) VALUES (?,?,?)", (k, v, "S1198 (NK Pathology)"))
f.commit()
print("DATA tables %s; settings %s" % (",".join(sorted(n)), " ".join("%s=%s" % r for r in f.execute("SELECT key, value FROM setting WHERE key LIKE 'lab.staff.%' ORDER BY key"))))
PY
); echo "   $D"
case "$D" in "DATA tables lab_answer,lab_discharge;"*) ;; *) restore "the data step";; esac
T0=$(date +%s); "$SYSTEMCTL" restart "$SVC" || restore "the restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
d1=$(door /finance/lab/subah); d2=$(door /finance/lab/fix); d3=$(door /finance/lab/discharge)
[ "$d1" = 403 ] && [ "$d2" = 403 ] && [ "$d3" = 403 ] || restore "the pages answer $d1 / $d2 / $d3 to an unsigned caller (403 wanted)"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback|S1198 lab staff app is not mounted|S1194 discharge page is not mounted|lab_door NOT mounted" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
say "[4/6] lab_door.py, lab_staff.py, lab_logo.png placed (backup .bak_S1198_$FROM), read back; $SVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); staff list, fix and discharge pages mounted and closed ($d1/$d2/$d3); the log clean"
L5=$(cd /tmp && PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 600 "$FPY" -W ignore -B "$KDIR/live_s1198.py" "$FIN" "$LAB/lab.db" "$FDB" "$SCR" 2>&1); rc=$?
echo "$L5" | cut -c1-300
[ $rc = 0 ] || restore "the live read: $(echo "$L5" | tail -1 | cut -c1-160)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
say "[5/6] on a copy of the live lab.db: the shapes proven, every page drawn, one discharge stamped and cancelled on the copy"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST') -- staff switch OFF. Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1198.sh"
