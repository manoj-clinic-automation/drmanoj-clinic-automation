#!/bin/bash
# =============================================================================
#  install_S1201_LAB_MASTERS.sh . kit S1201 (08-Dec-2026, NK Pathology session 662; his "Ok build please" 21:36 on
#   mock-up v2 YZL5vc8bP1K15BTm2Gbmut). K5: the lab's masters in one place, his page /finance/lab/masters (+ Dr Bhawna).
#   /root/finance/lab_door.py 4c0e64e7 (S1198) -> TO (one appended block mounting lab_masters_page.py on its blueprint);
#   NEW /root/finance/lab_masters_page.py . NEW /root/labdata/lab_masters.py (reads Labmate's MASTER tables only, from the
#   newest lab PC copy, with lab_reader's own reader) . NEW /root/labdata/masters/masters_sources.json (the walk-in card,
#   the outsource list, the package master, the website -- read 08-Dec-2026; no patient data).
#   lab_staff.py, lab_discharge.py, lab_reader.py, finance_app.py are NOT touched (each must be at its pin).
#   Data step: finance setting lab.masters.logins = bhawna (INSERT OR IGNORE); crontab # S1201_LAB_MASTERS (every 6 h);
#   lab.db gains lm_master + lm_master_meta (the loader's own). Every save on the page is a lab_answer row (kinds m_*),
#   already in the nightly export. Restart clinic-finance.
#  [3/6] the walk on a made-up lab.db through the real mount + the control (10 mutants red).
#  [5/6] the loader's first load of the LIVE newest copy (masters only), then the page's model on the live lab.db,
#        read-only, in the shape proven by j_analyse_S662 (22:16 08-Dec): >= 300 Labmate tests, >= 30 packages, the
#        bills of the last 24 months read, >= 30 card tests meeting Labmate (booking code). Counts and master names only.
#  One line (keeps running if the window closes; its output also in /root/deploy/S1201_install.log):
#    cd /root/deploy/repo && git pull --ff-only && rm -rf /tmp/s1201kit && \cp -rp /root/deploy/repo/deploy_kits/S1201_LAB_MASTERS /tmp/s1201kit && : > /root/deploy/S1201_install.log && (setsid nohup bash /tmp/s1201kit/install_S1201_LAB_MASTERS.sh > /root/deploy/S1201_install.log 2>&1 < /dev/null & tail -n +1 -f --pid=$! /root/deploy/S1201_install.log)
# =============================================================================
set -u
KIT="S1201_LAB_MASTERS"
KDIR="$(cd "$(dirname "$0")" && pwd)"
FIN="${FIN:-/root/finance}"; LAB="${LAB:-/root/labdata}"; FPY="${FPY:-/usr/bin/python3}"; FDB="${FDB:-$FIN/finance.db}"
RPY="${RPY:-$LAB/rvenv/bin/python3}"; CRONTAB="${CRONTAB:-crontab}"
LOCK="${LOCK:-/root/deploy/.claude_code_build.lock}"; SYSTEMCTL="${SYSTEMCTL:-systemctl}"; SVC="${SVC:-clinic-finance}"
FROM="4c0e64e7"; F="$FIN/lab_door.py"; BAK="$FIN/lab_door.py.bak_S1201_$FROM"
WALK_MIN="${WALK_MIN:-29}"; CONTROL_MIN="${CONTROL_MIN:-10}"
CRONLINE="25 */6 * * * cd $LAB && $RPY -B $LAB/lab_masters.py load >> $LAB/masters/load.log 2>&1 # S1201_LAB_MASTERS"
STAMP="$(date +%Y%m%d_%H%M%S)"; SCR="${TMPW:-/tmp}/s1201_inst_$STAMP"; TOOK_LOCK=0; PLACING=0; T0=$(date +%s)
m5() { md5sum "$1" 2>/dev/null | awk '{print $1}'; }
to_of() { awk -v f="$1" '$2==f{print $1}' "$KDIR/TO_PINS.md5"; }
say() { echo "$@"; }
hz() { if [ -n "${HEALTH_CMD:-}" ]; then $HEALTH_CMD; else curl -s -o /dev/null -m 8 -w '%{http_code}' "http://127.0.0.1:8106/finance/healthz"; fi; }
door() { if [ -n "${DOOR_CMD:-}" ]; then $DOOR_CMD "$1"; else curl -s -o /dev/null -m 20 -w '%{http_code}' -H "X-Finance-Cron: $TOK" "http://127.0.0.1:8106$1"; fi; }
flog() { if [ -n "${LOG_CMD:-}" ]; then $LOG_CMD; else journalctl -u "$SVC" --since "@$T0" --no-pager 2>/dev/null; fi; }
wait200() { local h=000; for _t in $(seq 1 20); do sleep "${NAP:-3}"; h=$(hz); [ "$h" = 200 ] && break; done; echo "$h"; }
release_lock() { [ "$TOOK_LOCK" = 1 ] || return 0; rm -f "${LOCK:?}/owner"; rmdir "$LOCK" 2>/dev/null; TOOK_LOCK=0; }
on_exit() { rm -f "$FIN/.lab_door.py.s1201" "$FIN/.lab_masters_page.py.s1201" "$LAB/.lab_masters.py.s1201" "$LAB/masters/.masters_sources.json.s1201"; release_lock; rm -rf "${SCR:?}"; find "$KDIR" -name __pycache__ -prune -exec rm -rf {} + 2>/dev/null; }
trap on_exit EXIT
stop() { say "$1"; release_lock; exit 1; }
restore() { PLACING=0; trap '' HUP INT TERM; say "!! RED after placing ($1) - putting it back"
  FIN="$FIN" LAB="$LAB" SYSTEMCTL="$SYSTEMCTL" SVC="$SVC" CRONTAB="$CRONTAB" bash "$KDIR/undo_s1201.sh" 2>&1 | sed 's/^/   /'
  say "   finance $(wait200). Send a photo of this screen to Claude."; release_lock; exit 1; }
on_sig() { if [ "$PLACING" = 1 ]; then restore "the session was interrupted while placing"; fi; say "!! interrupted - nothing placed"; release_lock; exit 1; }
trap on_sig HUP INT TERM
place() { # $1 kit file, $2 target, $3 mode, $4 pin name
  { cat "$KDIR/to/$1" > "$(dirname "$2")/.$1.s1201" && chmod "$3" "$(dirname "$2")/.$1.s1201" && mv -f "$(dirname "$2")/.$1.s1201" "$2"; } || restore "placing $1"
  [ "$(m5 "$2")" = "$(to_of "$4")" ] || restore "the read back of $1"; }

cd "$KDIR" || { say "!! cannot enter the kit folder"; exit 1; }
md5sum -c SUMS.md5 >/dev/null 2>&1 || { say "!! [1/6] SUMS.md5 gate failed - kit corrupt, nothing installed"; exit 1; }
[ "$(awk 'NR==1{print $1}' KIT_ID.txt)" = "$KIT" ] || { say "!! [1/6] KIT_ID.txt names another kit - nothing installed"; exit 1; }
for p in finance/lab_door.py finance/lab_masters_page.py labdata/lab_masters.py labdata/masters/masters_sources.json finance/lab_staff.py finance/lab_discharge.py; do
  [ "$(m5 "$KDIR/to/$(basename "$p")")" = "$(to_of "$p")" ] || { say "!! [1/6] the kit's $(basename "$p") is not at its TO pin - nothing installed"; exit 1; }; done
[ "$(m5 "$F")" = "$(to_of finance/lab_door.py)" ] && [ "$(m5 "$FIN/lab_masters_page.py")" = "$(to_of finance/lab_masters_page.py)" ] && [ "$(m5 "$LAB/lab_masters.py")" = "$(to_of labdata/lab_masters.py)" ] && { say "$KIT: ALREADY INSTALLED."; exit 0; }
mkdir -p "$SCR" && chmod 700 "$SCR" || { say "!! cannot make $SCR - nothing installed"; exit 1; }
if [ "${DRY:-0}" = 1 ]; then say "[1/6] DRY RUN: kit gates green; no lock"
elif mkdir "$LOCK" 2>/dev/null; then TOOK_LOCK=1; echo "$KIT $(date '+%Y-%m-%d %H:%M:%S')" > "$LOCK/owner"; say "[1/6] kit gates green; the build lock taken by $KIT"
else say "!! [1/6] another build holds the lock $LOCK (owner: $(cat "$LOCK/owner" 2>/dev/null || echo unknown)) - nothing installed. Run it again in five minutes."; exit 3; fi
[ "$(m5 "$F" | cut -c1-8)" = "$FROM" ] || stop "!! [2/6] $F is $(m5 "$F" | cut -c1-8), not $FROM - STOP, nothing installed. Tell Claude."
for p in finance/lab_staff.py finance/lab_discharge.py; do
  [ "$(m5 "$FIN/$(basename "$p")")" = "$(to_of "$p")" ] || stop "!! [2/6] $FIN/$(basename "$p") is not at its pin - STOP, nothing installed. Tell Claude."; done
[ "$(m5 "$LAB/lab_reader.py" | cut -c1-8)" = "f9a8af93" ] || stop "!! [2/6] $LAB/lab_reader.py is not at f9a8af93 (the loader uses its reader) - STOP, nothing installed. Tell Claude."
[ -e "$FIN/lab_masters_page.py" ] && stop "!! [2/6] $FIN/lab_masters_page.py already exists (not this kit's) - STOP, nothing installed. Tell Claude."
[ -e "$LAB/lab_masters.py" ] && stop "!! [2/6] $LAB/lab_masters.py already exists (not this kit's) - STOP, nothing installed. Tell Claude."
[ -s "$LAB/lab.db" ] || stop "!! [2/6] $LAB/lab.db is not there - STOP, nothing installed. Tell Claude."
[ -s "$FDB" ] || stop "!! [2/6] $FDB is not there - STOP, nothing installed. Tell Claude."
"$RPY" -c "import access_parser" 2>/dev/null || stop "!! [2/6] $RPY cannot import access_parser - STOP, nothing installed. Tell Claude."
SU=$("$SYSTEMCTL" show -p User "$SVC" 2>/dev/null | sed -n 's/^User=//p')
[ -z "$SU" ] || [ "$SU" = root ] || stop "!! [2/6] $SVC runs as '$SU', not root - it could not write lab.db (mode 600). Tell Claude."
TOK=$("$SYSTEMCTL" show -p Environment "$SVC" 2>/dev/null | tr ' ' '\n' | sed -n 's/^FINANCE_CRON_TOKEN=//p')
[ -n "$TOK" ] || [ -n "${DOOR_CMD:-}" ] || stop "!! [2/6] the finance service's cron token could not be read - nothing installed. Tell Claude."
f0=$(hz); [ "$f0" = 200 ] || stop "!! [2/6] finance answers $f0 before the install - nothing installed"
for f in to/lab_door.py to/lab_masters_page.py to/lab_masters.py walk_s1201.py control_s1201.py live_s1201.py; do
  PYTHONPYCACHEPREFIX="$SCR/pyc" "$FPY" -W ignore -m py_compile "$KDIR/$f" || stop "!! [2/6] $f does not compile - nothing installed"; done
"$FPY" -c "import json,sys; json.load(open(sys.argv[1]))" "$KDIR/to/masters_sources.json" || stop "!! [2/6] masters_sources.json does not read - nothing installed"
say "[2/6] lab_door.py at $FROM; lab_staff, lab_discharge, lab_reader at their pins; lab.db, finance.db, the reader's Python there; $SVC runs as ${SU:-root}; finance $f0; the kit compiles"
W1=$(cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 300 "$FPY" -W ignore -B "$KDIR/walk_s1201.py" "$KDIR/to" 2>&1); R1=$(echo "$W1" | tail -1)
case "$R1" in "WALK "*) a=${R1#WALK }; [ "${a%/*}" = "${a#*/}" ] && [ "${a%/*}" -ge "$WALK_MIN" ] || { echo "$W1" | grep -E "^RED" | head -8 | cut -c1-260; stop "!! [3/6] the walk: $R1 - nothing installed"; };;
  *) echo "$W1" | tail -4 | cut -c1-220; stop "!! [3/6] the walk did not finish: $R1 - nothing installed";; esac
C1=$(cd /tmp && TMPDIR="$SCR" PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 900 "$FPY" -W ignore -B "$KDIR/control_s1201.py" "$KDIR/to" 2>&1); RC=$(echo "$C1" | tail -1)
case "$RC" in "CONTROL "*) a=${RC#CONTROL }; [ "${a%/*}" -ge "$CONTROL_MIN" ] || { echo "$C1" | grep -v " red " | head -6; stop "!! [3/6] the control: $RC - nothing installed"; };;
  *) echo "$C1" | tail -3 | cut -c1-220; stop "!! [3/6] the control did not finish - nothing installed";; esac
say "[3/6] the walk on a made-up lab.db (the real mount): $R1; the control: ${RC#CONTROL } mutants red"
if [ "${DRY:-0}" = 1 ]; then say "-- DRY RUN: every gate, the walk and the control green; NOTHING written"; exit 0; fi
PLACING=1
cp -p "$F" "$BAK" || restore "the backup"
mkdir -p "$LAB/masters" && chmod 700 "$LAB/masters" || restore "making $LAB/masters"
place masters_sources.json "$LAB/masters/masters_sources.json" 600 labdata/masters/masters_sources.json
place lab_masters.py "$LAB/lab_masters.py" 700 labdata/lab_masters.py
place lab_masters_page.py "$FIN/lab_masters_page.py" 644 finance/lab_masters_page.py
place lab_door.py "$F" 644 finance/lab_door.py
D=$(cd /tmp && PYTHONPYCACHEPREFIX="$SCR/pyc" "$FPY" -W ignore -B - "$FDB" 2>&1 <<'PY'
import sqlite3, sys
f = sqlite3.connect(sys.argv[1], timeout=30); f.execute("PRAGMA busy_timeout=30000")
f.execute("INSERT OR IGNORE INTO setting (key, value, note) VALUES ('lab.masters.logins', 'bhawna', 'S1201 (NK Pathology)')")
f.commit()
print("DATA setting lab.masters.logins=%s" % f.execute("SELECT value FROM setting WHERE key='lab.masters.logins'").fetchone()[0])
PY
); echo "   $D"
case "$D" in "DATA setting lab.masters.logins="*) ;; *) restore "the data step";; esac
CT=$("$CRONTAB" -l 2>/dev/null | grep -v '# S1201_LAB_MASTERS'); NCT=$(echo "$CT" | grep -c .)
{ [ -n "$CT" ] && echo "$CT"; echo "$CRONLINE"; } | "$CRONTAB" - || restore "the crontab line"
[ "$("$CRONTAB" -l 2>/dev/null | grep -v '# S1201_LAB_MASTERS' | grep -c .)" = "$NCT" ] || restore "the crontab's other lines changed"
[ "$("$CRONTAB" -l 2>/dev/null | grep -c '# S1201_LAB_MASTERS')" = 1 ] || restore "the crontab read back"
T0=$(date +%s); "$SYSTEMCTL" restart "$SVC" || restore "the restart"
[ "${REHEARSE_RED_AT:-}" = 4 ] && restore "rehearsal: a forced red at [4/6]"
c1=$(wait200); [ "$c1" = 200 ] || restore "finance healthz $c1 after the restart"
d1=$(door /finance/lab/masters); d2=$(door /finance/lab/fix); d3=$(door /finance/lab/discharge)
[ "$d1" = 403 ] && [ "$d2" = 403 ] && [ "$d3" = 403 ] || restore "the pages answer $d1 / $d2 / $d3 to an unsigned caller (403 wanted)"
sleep "${NAP:-3}"; bad=$(flog | grep -iE "Traceback|S1201 masters page is not mounted|S1198 lab staff app is not mounted|S1194 discharge page is not mounted" | head -3)
[ -z "$bad" ] || restore "the service log after the restart: $(echo "$bad" | head -1 | cut -c1-140)"
say "[4/6] lab_door.py, lab_masters_page.py, lab_masters.py, masters_sources.json placed (backup .bak_S1201_$FROM), read back; cron # S1201_LAB_MASTERS; $SVC restarted $(TZ=Asia/Kolkata date '+%H:%M IST') (finance $c1); masters, fix and discharge pages mounted and closed ($d1/$d2/$d3); the log clean"
L1=$(cd "$LAB" && timeout 900 "$RPY" -B "$LAB/lab_masters.py" load 2>&1); rc=$?; echo "   $L1" | cut -c1-300
[ $rc = 0 ] || restore "the first load: $(echo "$L1" | tail -1 | cut -c1-160)"
L2=$(cd "$LAB" && "$RPY" -B "$LAB/lab_masters.py" report 2>&1); echo "$L2" | sed 's/^/   /' | cut -c1-400
L5=$(cd /tmp && PYTHONPYCACHEPREFIX="$SCR/pyc" timeout 300 "$FPY" -W ignore -B "$KDIR/live_s1201.py" "$FIN" "$LAB/lab.db" 2>&1); rc=$?
echo "$L5" | sed 's/^/   /' | cut -c1-300
[ $rc = 0 ] || restore "the live read: $(echo "$L5" | tail -1 | cut -c1-160)"
[ "${REHEARSE_RED_AT:-}" = 5 ] && restore "rehearsal: a forced red at [5/6]"
say "[5/6] Labmate's masters read from the newest copy; the page's Labmate side proven on the live lab.db"
say "[6/6] $KIT INSTALLED $(TZ=Asia/Kolkata date '+%d-%b %H:%M IST'). Undo: bash /root/deploy/repo/deploy_kits/$KIT/undo_s1201.sh"
