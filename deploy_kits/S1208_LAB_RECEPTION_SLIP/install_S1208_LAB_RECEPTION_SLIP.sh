#!/bin/bash
# =============================================================================
#  install_S1208_LAB_RECEPTION_SLIP.sh . kit S1208 (09-Dec-2026, NK Pathology session 666; the owner 11:29: "the booking
#  slip number might be missed by staff in Labmate, so reception entry should help -- they will enter lab serial number
#  and booking slip number both"). Installs S1207_LAB_REQ_NO first when it is not in yet (one line for both).
#   /finance/lab/aaya   reception (Hindi): slip no. + Lab No. -> "मिला — सेव करें"; each entry checked against Labmate's
#                       "Req. No"; the day's Labmate bills with a slip number nowhere, asked for one box each
#   /finance/lab/slips  his check (English): per day Labmate vs reception; what to act on; the slip books
#   /root/finance/lab_reception.py  NEW (writes only its own table lab_reception in lab.db)
#   /root/finance/lab_door.py       2d63e1ec -> TO (one mount block, as S1194/S1198/S1201)
#   /root/finance/lab_staff.py      3bc49ce0 -> TO (one button on the morning list: "सैंपल आया")
#   setting lab.reception.on = 1 (who: lab.reception.logins, else lab.staff.logins; the owner always). clinic-finance restarted.
#  [3/6] the walk through the real mount on a made-up lab.db (18) + the control (9 mutants red).
#  [5/6] live_s1208.py on the live lab.db, read only: the last 14 days' counts (no name, no number).
#  One line (keeps running if the window closes; its output also in /root/deploy/S1208_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1208kit && \cp -rp /root/deploy/repo/deploy_kits/S1208_LAB_RECEPTION_SLIP /tmp/s1208kit && : > /root/deploy/S1208_install.log && (setsid nohup bash /tmp/s1208kit/install_S1208_LAB_RECEPTION_SLIP.sh > /root/deploy/S1208_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1208_install.log)
# =============================================================================
set -u
KIT="S1208_LAB_RECEPTION_SLIP"
KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; FPY="${FPY:-/usr/bin/python3}"; FDB="${FDB:-$FIN/finance.db}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
K1207="${K1207:-/root/deploy/repo/deploy_kits/S1207_LAB_REQ_NO}"
D_FROM="2d63e1ec"; S_FROM="3bc49ce0"; R1207="614e776c"
WALK_MIN="${WALK_MIN:-18}"; CONTROL_MIN="${CONTROL_MIN:-9}"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1208_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:8106/finance/healthz"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 20 -w '%{http_code}' -H "X-Finance-Cron: $TOK" "http://127.0.0.1:8106$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$SVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$FIN/.lab_door.py.s1208" "$FIN/.lab_staff.py.s1208" "$FIN/.lab_reception.py.s1208"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  FIN="$FIN" SYSTEMCTL="$SYSTEMCTL" SVC="$SVC" bash "$KDIR/undo_s1208.sh" 2>&1 | sed 's/^/   /'
  say "   finance $(wait200). Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
place() { # $1 kit file, $2 target, $3 mode, $4 pin name
  { cat "$KDIR/to/$1" > "$(dirname "$2")/.$1.s1208" && chmod "$3" "$(dirname "$2")/.$1.s1208" && mv -f "$(dirname "$2")/.$1.s1208" "$2"; } || restore "placing $1"
  [ "$(m5 "$2")" = "$(to_of "$4")" ] || restore "the read back of $1"; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for p in finance/lab_door.py finance/lab_staff.py finance/lab_reception.py; do
  [ "$(m5 "$KDIR/to/$(basename "$p")")" = "$(to_of "$p")" ] || { say "!! [1/6] the kit's $(basename "$p") is not at its TO pin - nothing installed"; exit 1; }; done
# S1207 first (the slip-number column this page checks against), when it is not in yet
RL=$(m5 "$LAB/lab_reader.py" | cut -c1-8)
if [ "$RL" != "$R1207" ] && [ "${DRY:-0}" != 1 ]; then
  [ -s "$K1207/install_S1207_LAB_REQ_NO.sh" ] || { say "!! [1/6] lab_reader.py is $RL and the S1207 kit is not at $K1207 - nothing installed"; exit 1; }
  say "[0/6] S1207_LAB_REQ_NO first (lab_reader.py is $RL):"
  O7=$(LAB="$LAB" bash "$K1207/install_S1207_LAB_REQ_NO.sh" 2>&1); echo "$O7" | sed 's/^/   /' | cut -c1-300
  echo "$O7" | tail -1 | grep -qE "S1207_LAB_REQ_NO (INSTALLED|: ALREADY INSTALLED)" || { say "!! S1207 did not install - S1208 not started. Send a photo of this screen to Claude."; exit 1; }
fi
[ "$(m5 "$FIN/lab_door.py")" = "$(to_of finance/lab_door.py)" ] && [ "$(m5 "$FIN/lab_staff.py")" = "$(to_of finance/lab_staff.py)" ] && [ "$(m5 "$FIN/lab_reception.py")" = "$(to_of finance/lab_reception.py)" ] && { say "$KIT: ALREADY INSTALLED."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
[ "$(m5 "$FIN/lab_door.py" | cut -c1-8)" = "$D_FROM" ] || stop "!! [2/6] $FIN/lab_door.py is $(m5 "$FIN/lab_door.py" | cut -c1-8), not $D_FROM - STOP, nothing installed. Tell Claude."
[ "$(m5 "$FIN/lab_staff.py" | cut -c1-8)" = "$S_FROM" ] || stop "!! [2/6] $FIN/lab_staff.py is $(m5 "$FIN/lab_staff.py" | cut -c1-8), not $S_FROM - STOP, nothing installed. Tell Claude."
[ "$(m5 "$KDIR/was/lab_door.py" | cut -c1-8)" = "$D_FROM" ] && [ "$(m5 "$KDIR/was/lab_staff.py" | cut -c1-8)" = "$S_FROM" ] || stop "!! [2/6] the kit's was/ files are not the live files - nothing installed"
[ -e "$FIN/lab_reception.py" ] && stop "!! [2/6] $FIN/lab_reception.py already exists (not this kit's) - STOP, nothing installed. Tell Claude."
[ "${DRY:-0}" = 1 ] || [ "$(m5 "$LAB/lab_reader.py" | cut -c1-8)" = "$R1207" ] || stop "!! [2/6] $LAB/lab_reader.py is not at $R1207 (S1207) - STOP, nothing installed. Tell Claude."
[ -s "$LAB/lab.db" ] || stop "!! [2/6] $LAB/lab.db is not there - STOP, nothing installed. Tell Claude."
[ -s "$FDB" ] || stop "!! [2/6] $FDB is not there - STOP, nothing installed. Tell Claude."
SU=$("$SYSTEMCTL" show -p User "$SVC" 2>/dev/null | sed -n 's/^User=//p')
[ -z "$SU" ] || [ "$SU" = root ] || stop "!! [2/6] $SVC runs as '$SU', not root - it could not write lab.db (mode 600). Tell Claude."
TOK=$("$SYSTEMCTL" show -p Environment "$SVC" 2>/dev/null | tr ' ' '\n' | sed -n 's/^FINANCE_CRON_TOKEN=//p')
[ -n "$TOK" ] || [ -n "${DOOR_CMD:-}" ] || stop "!! [2/6] the finance service's cron token could not be read - nothing installed. Tell Claude."
f0=$(hz); [ "$f0" = 200 ] || stop "!! [2/6] finance answers $f0 before the install - nothing installed"
for f in to/lab_door.py to/lab_staff.py to/lab_reception.py walk_s1208.py control_s1208.py live_s1208.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$FPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile - nothing installed"; done
say "[2/6] lab_door.py at $D_FROM, lab_staff.py at $S_FROM, lab_reader.py at S1207; lab.db, finance.db there; $SVC runs as ${SU:-root}; finance $f0; the kit compiles"
W1=$(cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 300 "$FPY" -W ignore -B "$KDIR/walk_s1208.py" "$KDIR/to" 2>&1); R1=$(echo "$W1" | tail -1)
case "$R1" in "WALK "*) a=${R1#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ] || { echo "$W1" | grep -E "^RED" | head -8 | cut -c1-260; stop "!! [3/6] the walk: $R1 - nothing installed"; };;
  *) echo "$W1" | tail -4 | cut -c1-220; stop "!! [3/6] the walk did not finish: $R1 - nothing installed";; esac
C1=$(cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 900 "$FPY" -W ignore -B "$KDIR/control_s1208.py" "$KDIR/to" 2>&1); RC=$(echo "$C1" | tail -1)
case "$RC" in "CONTROL "*) a=${RC#CONTROL }; [ "${a%/*}" -ge "$CONTROL_MIN" ] || { echo "$C1" | grep -v " red " | head -6; stop "!! [3/6] the control: $RC - nothing installed"; };;
  *) echo "$C1" | tail -3 | cut -c1-220; stop "!! [3/6] the control did not finish - nothing installed";; esac
say "[3/6] the walk through the real mount on a made-up lab.db: $R1; the control: ${RC#CONTROL } mutants red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
PLACING=1
cp -p "$FIN/lab_door.py" "$FIN/lab_door.py.bak_S1208_$D_FROM" && cp -p "$FIN/lab_staff.py" "$FIN/lab_staff.py.bak_S1208_$S_FROM" || restore "the backups"
place lab_reception.py "$FIN/lab_reception.py" 644 finance/lab_reception.py
place lab_staff.py "$FIN/lab_staff.py" 644 finance/lab_staff.py
place lab_door.py "$FIN/lab_door.py" 644 finance/lab_door.py
D=$(cd /tmp && PYTHONPYCACHEPREFIX="$SCR/pyc" "$FPY" -W ignore -B - "$FDB" "$LAB/lab.db" "$FIN" 2>&1 <<'PY'
import sqlite3, sys
sys.path.insert(0, sys.argv[3])
import lab_reception as R
f = sqlite3.connect(sys.argv[1], timeout=30); f.execute("PRAGMA busy_timeout=30000")
f.execute("INSERT OR IGNORE INTO setting (key, value, note) VALUES ('lab.reception.on', '1', 'S1208 (NK Pathology)')")
f.commit()
c = sqlite3.connect(sys.argv[2], timeout=30); c.execute("PRAGMA busy_timeout=30000")
for s in R.SCHEMA:
    c.execute(s)
c.commit()
print("DATA setting lab.reception.on=%s . table lab_reception %d" % (
    f.execute("SELECT value FROM setting WHERE key='lab.reception.on'").fetchone()[0],
    c.execute("SELECT COUNT(*) FROM sqlite_master WHERE name='lab_reception'").fetchone()[0]))
PY
); echo "   $D"
case "$D" in "DATA setting lab.reception.on="*" table lab_reception 1") ;; *) restore "the data step";; esac
T0=$(date +%s); "$SYSTEMCTL" restart "$SVC" || restore "the restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
d1=$(door /finance/lab/aaya); d2=$(door /finance/lab/slips); d3=$(door /finance/lab/subah); d4=$(door /finance/lab/masters); d5=$(door /finance/lab/discharge)
[ "$d1$d2$d3$d4$d5" = 403403403403403 ] || restore "the pages answer $d1/$d2/$d3/$d4/$d5 to an unsigned caller (403 wanted)"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback|is not mounted" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
say "[4/6] lab_reception.py, lab_staff.py, lab_door.py placed (backups .bak_S1208_*), read back; lab.reception.on 1; $SVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); reception, check, morning list, masters, discharge mounted and closed; the log clean"
L5=$(cd /tmp && PYTHONPYCACHEPREFIX="$SCR/pyc" TZ=Asia/Kolkata timeout 300 "$FPY" -W ignore -B "$KDIR/live_s1208.py" "$FIN" "$LAB/lab.db" 2>&1); rc=$?
echo "$L5" | sed 's/^/   /' | cut -c1-300
[ $rc = 0 ] || restore "the live read: $(echo "$L5" | tail -1 | cut -c1-160)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
say "[5/6] the reception check read the live lab.db (counts above)"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1208.sh"
